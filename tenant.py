"""Ko'p mijozli (white-label) qatlam.

Har bir mijoz (tenant) = o'z boti, o'z bazasi (tenants/t<ID>.db), o'z sozlamalari (karta, admin, qo'llab-quvvatlash).
ID=0 — platforma egasining o'z boti (eski data.db va Render env sozlamalari, hech narsa o'zgarmaydi).

Joriy mijoz `CUR` (contextvars) orqali aniqlanadi: webhook, API so'rovi yoki ishchi (worker) tsikli uni o'rnatadi.
database.py (db, q), config.py (BOT_TOKEN, ADMIN_ID, PAY...) va main.py (bot) shu kontekstga qarab ishlaydi.

Platforma ma'lumotlari (mijozlar ro'yxati, ulgurji balans, yozuvlar) alohida master.db da turadi.
"""
import base64, contextvars, hashlib, json, os, secrets, sqlite3, threading, time
import logging
import cloud

CUR = contextvars.ContextVar("tenant", default=None)
_ml = threading.Lock()
DATA_DIR = os.getenv("DATA_DIR", "").strip()   # Render Disk ulangan papka (masalan /data): barcha bazalar shu yerda saqlanadi
if DATA_DIR: os.makedirs(DATA_DIR, exist_ok=True)
MASTER_PATH = os.getenv("MASTER_DB", os.path.join(DATA_DIR, "master.db"))
TENANT_DIR = os.getenv("TENANT_DIR", os.path.join(DATA_DIR, "tenants"))

cloud.restore(MASTER_PATH)
_m = sqlite3.connect(MASTER_PATH, check_same_thread=False, isolation_level=None)
_m.row_factory = sqlite3.Row
for _p in ("PRAGMA journal_mode=WAL", "PRAGMA synchronous=NORMAL", "PRAGMA busy_timeout=5000"):
    try: _m.execute(_p)
    except sqlite3.Error: pass
_m.executescript("""
CREATE TABLE IF NOT EXISTS tenants(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  owner_uid INTEGER NOT NULL,              -- mijozning Telegram ID si (botda admin bo'ladi)
  token_enc TEXT NOT NULL,                 -- BotFather tokeni (shifrlangan)
  bot_id INTEGER UNIQUE,                   -- tokenning bot ID si (bitta bot ikki marta ulanmasin)
  bot_username TEXT DEFAULT '',
  secret TEXT NOT NULL,                    -- webhook yo'li va X-Telegram-Bot-Api-Secret-Token uchun
  status TEXT DEFAULT 'active',            -- active | paused | deleted
  cfg TEXT DEFAULT '{}',                   -- JSON: karta, egasi, qo'llab-quvvatlash, kanal va h.k.
  wallet REAL DEFAULT 0,                   -- ulgurji balans (somoni): mijoz sizga to'ldirgan pul
  markup REAL,                             -- shu mijoz uchun ustama (%), NULL = umumiy
  created REAL
);
CREATE TABLE IF NOT EXISTS wallet_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT, tid INTEGER, amount REAL, kind TEXT, ref TEXT DEFAULT '', ts REAL
);
CREATE INDEX IF NOT EXISTS ix_wallet_log ON wallet_log(tid, id);
CREATE TABLE IF NOT EXISTS platform_cfg(k TEXT PRIMARY KEY, v TEXT);
""")

# ---------- Tokenni shifrlash (TENANT_KEY env, Fernet) ----------
def _fernet():
    key = os.getenv("TENANT_KEY", "").strip()
    if not key: raise RuntimeError("TENANT_KEY o'rnatilmagan (Render Environment). Yaratish: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\"")
    from cryptography.fernet import Fernet
    return Fernet(key.encode())
def enc(s): return _fernet().encrypt(s.encode()).decode()
def dec(s): return _fernet().decrypt(s.encode()).decode()

class Tenant:
    """Bitta mijoz. id=0 — platforma egasining o'z boti (sozlamalar env'dan)."""
    def __init__(self, row=None):
        self.row = row
        self.id = 0 if row is None else row["id"]
        self.owner_uid = 0 if row is None else row["owner_uid"]
        self.status = "active" if row is None else row["status"]
        self.secret = "" if row is None else row["secret"]
        self.bot_username = "" if row is None else (row["bot_username"] or "")
        try: self._cfg = {} if row is None else json.loads(row["cfg"] or "{}")
        except Exception: self._cfg = {}
        self._token = None; self.bot = None
    @property
    def token(self):
        if self._token is None: self._token = dec(self.row["token_enc"]) if self.row is not None else ""
        return self._token
    def cfg(self, k, default=""): return self._cfg.get(k, default)
    @property
    def wallet(self):
        return 0.0 if self.row is None else (get(self.id).row["wallet"] if get(self.id) else 0.0)
    def __repr__(self): return f"<Tenant {self.id} @{self.bot_username}>"

OWNER = Tenant(None)              # id=0
_cache = {0: OWNER}               # id -> Tenant
def _load(row):
    t = Tenant(row); _cache[t.id] = t; return t
def get(tid):
    tid = int(tid or 0)
    if tid == 0: return OWNER
    with _ml:
        row = _m.execute("SELECT * FROM tenants WHERE id=?", (tid,)).fetchone()
    if not row or row["status"] == "deleted":
        _cache.pop(tid, None); return None
    c = _cache.get(tid)
    if c is not None and c.row is not None and c.row["token_enc"] == row["token_enc"]:
        c.row = row; c.status = row["status"]
        try: c._cfg = json.loads(row["cfg"] or "{}")
        except Exception as _e: logging.getLogger("donat").warning("tenant.py:94 e'tiborsiz xato: %r", _e)
        return c
    return _load(row)
def active():
    """Faol mijozlar (ID=0 ham shu yerda): workerlar shu ro'yxat bo'yicha aylanadi."""
    with _ml:
        rows = _m.execute("SELECT id FROM tenants WHERE status='active' ORDER BY id").fetchall()
    out = [OWNER]
    for r in rows:
        t = get(r["id"])
        if t: out.append(t)
    return out
def current():
    return CUR.get() or OWNER
class use:
    """with tenant.use(t): ...  (sync) yoki  async with tenant.use(t): ..."""
    def __init__(self, t): self.t = t
    def __enter__(self): self.tok = CUR.set(self.t); return self.t
    def __exit__(self, *a): CUR.reset(self.tok)
    async def __aenter__(self): return self.__enter__()
    async def __aexit__(self, *a): self.__exit__()

# ---------- Mijoz qo'shish / yangilash ----------
CFG_KEYS = ("pay_value", "pay_holder", "pay_type", "support", "channel_url", "lessons_url", "shop_name", "orders_channel")
def create(owner_uid, token, bot_id, bot_username):
    """Yangi mijoz. None = bu bot allaqachon ulangan."""
    with _ml:
        if _m.execute("SELECT 1 FROM tenants WHERE bot_id=? AND status!='deleted'", (bot_id,)).fetchone(): return None
        _m.execute("DELETE FROM tenants WHERE bot_id=? AND status='deleted'", (bot_id,))
        tid = _m.execute("INSERT INTO tenants(owner_uid,token_enc,bot_id,bot_username,secret,created) VALUES(?,?,?,?,?,?)",
                         (int(owner_uid), enc(token), int(bot_id), bot_username or "", secrets.token_urlsafe(24), time.time())).lastrowid
    return get(tid)
def set_cfg(tid, **kw):
    with _ml:
        r = _m.execute("SELECT cfg FROM tenants WHERE id=?", (tid,)).fetchone()
        if not r: return False
        c = json.loads(r["cfg"] or "{}")
        for k, v in kw.items():
            if k in CFG_KEYS: c[k] = str(v)[:200]
        _m.execute("UPDATE tenants SET cfg=? WHERE id=?", (json.dumps(c, ensure_ascii=False), tid))
    get(tid); return True
def set_status(tid, status):
    with _ml: _m.execute("UPDATE tenants SET status=? WHERE id=?", (status, tid))
    _cache.pop(int(tid), None)
def by_owner(owner_uid):
    with _ml: r = _m.execute("SELECT id FROM tenants WHERE owner_uid=? AND status!='deleted' ORDER BY id", (int(owner_uid),)).fetchall()
    return [get(x["id"]) for x in r if get(x["id"])]

# ---------- Ulgurji balans (mijoz sizdan oldindan to'laydi) ----------
def wallet_add(tid, amount, kind, ref=""):
    """Atomik. Manfiy summa = yechish; balans yetmasa None. Qaytaradi: yangi balans."""
    with _ml:
        _m.execute("BEGIN IMMEDIATE")
        try:
            r = _m.execute("UPDATE tenants SET wallet=wallet+? WHERE id=? AND wallet+?>=0", (amount, tid, amount))
            if r.rowcount == 0: _m.execute("ROLLBACK"); return None
            _m.execute("INSERT INTO wallet_log(tid,amount,kind,ref,ts) VALUES(?,?,?,?,?)", (tid, amount, kind, str(ref), time.time()))
            bal = _m.execute("SELECT wallet FROM tenants WHERE id=?", (tid,)).fetchone()[0]
            _m.execute("COMMIT"); return bal
        except BaseException:
            try: _m.execute("ROLLBACK")
            except Exception as _e: logging.getLogger("donat").warning("tenant.py:155 e'tiborsiz xato: %r", _e)
            raise
def wallet_log(tid, limit=50):
    with _ml: return _m.execute("SELECT * FROM wallet_log WHERE tid=? ORDER BY id DESC LIMIT ?", (tid, limit)).fetchall()
def pcfg_get(k, default=None):
    with _ml: r = _m.execute("SELECT v FROM platform_cfg WHERE k=?", (k,)).fetchone()
    return r["v"] if r else default
def pcfg_set(k, v):
    with _ml: _m.execute("INSERT OR REPLACE INTO platform_cfg(k,v) VALUES(?,?)", (k, str(v)))
