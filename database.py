import json, base64
import sqlite3, secrets, threading, hashlib, time, os
import logging, persist, cloud, tenant as T
_l = threading.Lock()
_cl = threading.Lock()   # ulanish ochish uchun alohida qulf (q() ichidan chaqirilganda _l bilan to'qnashmasligi uchun)
_INIT_HOOKS = []

def _sec_keys():
    """Shifrlash kalitlari: birinchisi bilan yoziladi, hammasi bilan o'qiladi (kalit manbai almashsa ham eski ma'lumot ochiladi)."""
    from cryptography.fernet import Fernet
    out = []
    for n in ("AUTH_SECRET", "TENANT_KEY", "BOT_TOKEN"):
        v = (os.getenv(n) or "").strip()
        if v: out.append(Fernet(base64.urlsafe_b64encode(hashlib.sha256(("mk|" + v).encode()).digest())))
    return out
def sec_enc(s):
    """Akkaunt login/parolini bazada shifrlab saqlaydi ('enc1:' belgisi bilan)."""
    s = s or ""
    if s.startswith("enc1:"): return s
    ks = _sec_keys()
    if not ks: logging.warning("AUTH_SECRET/BOT_TOKEN yo'q: akkaunt ma'lumoti shifrlanmadi"); return s
    return "enc1:" + ks[0].encrypt(s.encode()).decode()
def sec_dec(s):
    s = s or ""
    if not s.startswith("enc1:"): return s   # eski (shifrlanmagan) yozuv
    for k in _sec_keys():
        try: return k.decrypt(s[5:].encode()).decode()
        except Exception: continue
    logging.error("sec_dec: kalit mos kelmadi"); return ""
def add_init(fn):
    """Boshqa modul (masalan webauth) o'z jadvallarini har bir mijoz bazasida yaratishi uchun."""
    _INIT_HOOKS.append(fn)
    for c in _CONNS.values(): fn(c)
_CONNS = {}   # tenant id -> sqlite ulanish

def _init(db):
    """Bitta mijoz bazasining tuzilmasini yaratadi/yangilaydi (har ulanishda)."""
    db.execute("CREATE TABLE IF NOT EXISTS adminlock(id INTEGER PRIMARY KEY CHECK(id=1), pin_hash TEXT, salt TEXT, fails INTEGER DEFAULT 0, lock_until REAL DEFAULT 0)")
    db.execute("CREATE TABLE IF NOT EXISTS adminlog(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, action TEXT, detail TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
    db.execute("CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, kind TEXT, detail TEXT, ts DATETIME DEFAULT CURRENT_TIMESTAMP, seen INTEGER DEFAULT 0)")
    db.execute("CREATE TABLE IF NOT EXISTS savedids(uid INTEGER, game_id TEXT, pid TEXT, fields TEXT, region TEXT DEFAULT '', nick TEXT DEFAULT '', ts REAL, PRIMARY KEY(uid,game_id,pid))")
    db.execute("CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, closed INTEGER DEFAULT 0, ts REAL, upd REAL, last_from TEXT DEFAULT 'u', u_unread INTEGER DEFAULT 0, a_unread INTEGER DEFAULT 0)")
    db.execute("CREATE TABLE IF NOT EXISTS tmsgs(id INTEGER PRIMARY KEY AUTOINCREMENT, tid INTEGER, frm TEXT, text TEXT, ts REAL)")
    if "fid" not in [c[1] for c in db.execute("PRAGMA table_info(tmsgs)")]:
        db.execute("ALTER TABLE tmsgs ADD COLUMN fid TEXT")   # ovozli xabar: Telegram file_id
    db.execute("CREATE INDEX IF NOT EXISTS ix_tmsgs ON tmsgs(tid,id)")
    db.execute("CREATE INDEX IF NOT EXISTS ix_tickets_uid ON tickets(uid)")
    db.execute("CREATE TABLE IF NOT EXISTS rewards(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, oid INTEGER, ts DATETIME DEFAULT CURRENT_TIMESTAMP)")
    db.execute("CREATE TABLE IF NOT EXISTS dc_orders(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, base_amount INTEGER, unique_amount REAL, ucents INTEGER, status TEXT DEFAULT 'pending', created_at REAL, expires_at REAL, paid_at REAL)")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_dc_pending ON dc_orders(ucents) WHERE status='pending'")
    for _p in ("PRAGMA journal_mode=WAL", "PRAGMA synchronous=NORMAL", "PRAGMA busy_timeout=5000", "PRAGMA temp_store=MEMORY", "PRAGMA cache_size=-16000", "PRAGMA mmap_size=134217728"):
        try: db.execute(_p)
        except sqlite3.Error: pass
    db.executescript("""
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,lang TEXT DEFAULT 'ru',balance REAL DEFAULT 0,spent REAL DEFAULT 0,ref TEXT,invited_by INTEGER,paid INTEGER DEFAULT 0,bonus REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,title TEXT,pid TEXT,price REAL,status TEXT DEFAULT 'pending',ts DATETIME DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS topups(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,amount REAL,status TEXT DEFAULT 'pending',ts DATETIME DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS ratings(oid INTEGER PRIMARY KEY,uid INTEGER,stars INTEGER);
CREATE TABLE IF NOT EXISTS dxmap(item_id TEXT,region TEXT,product_id TEXT,PRIMARY KEY(item_id,region));
CREATE TABLE IF NOT EXISTS dxcat(product_id TEXT PRIMARY KEY,game_id TEXT,region TEXT,region_title TEXT,name TEXT,tab TEXT,emoji TEXT,price_usd REAL,fields TEXT,kind TEXT,sort INTEGER,qmin INTEGER,qmax INTEGER,active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS dxgames(game_id TEXT PRIMARY KEY,cat TEXT,q TEXT);
CREATE TABLE IF NOT EXISTS rhash(h TEXT PRIMARY KEY,tid INTEGER);
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);
CREATE TABLE IF NOT EXISTS catover(item_id TEXT PRIMARY KEY,name TEXT,price REAL,hidden INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS catcust(id INTEGER PRIMARY KEY AUTOINCREMENT,game_id TEXT,region TEXT,tab TEXT,name TEXT,price REAL,sku TEXT DEFAULT '',hidden INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS catregion(game_id TEXT,region TEXT,title TEXT,hidden INTEGER DEFAULT 0,PRIMARY KEY(game_id,region));
CREATE TABLE IF NOT EXISTS gamehide(game_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS cattab(item_id TEXT PRIMARY KEY,tab TEXT);
CREATE TABLE IF NOT EXISTS gameinfo(game_id TEXT,pos INTEGER,img BLOB,txt TEXT,ver INTEGER,PRIMARY KEY(game_id,pos));
CREATE TABLE IF NOT EXISTS autogames(game_id TEXT PRIMARY KEY,name TEXT,cats TEXT,banned INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS cattabname(game_id TEXT,old TEXT,new TEXT,PRIMARY KEY(game_id,old));
CREATE TABLE IF NOT EXISTS gameicon(game_id TEXT PRIMARY KEY,url TEXT);
CREATE TABLE IF NOT EXISTS fin(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,title TEXT,amount REAL,ts DATETIME DEFAULT CURRENT_TIMESTAMP);
""")
    for _c in ("game", "item", "nick", "dx_id", "dx_fields"):
        try: db.execute(f"ALTER TABLE orders ADD COLUMN {_c} TEXT DEFAULT ''")
        except sqlite3.OperationalError: pass
    try: db.execute("ALTER TABLE users ADD COLUMN lang_set INTEGER DEFAULT 0")
    except sqlite3.OperationalError: pass
    try: db.execute("ALTER TABLE users ADD COLUMN phone TEXT DEFAULT ''")
    except sqlite3.OperationalError: pass
    for _c, _t in (("username", "TEXT DEFAULT ''"), ("blocked", "INTEGER DEFAULT 0"), ("joined", "TEXT"), ("frozen_until", "REAL DEFAULT 0"), ("frozen_reason", "TEXT DEFAULT ''")):
        try: db.execute(f"ALTER TABLE users ADD COLUMN {_c} {_t}")
        except sqlite3.OperationalError: pass
    for _c, _t in (("text", "TEXT DEFAULT ''"), ("reply", "TEXT DEFAULT ''"), ("ts", "TEXT")):
        try: db.execute(f"ALTER TABLE ratings ADD COLUMN {_c} {_t}")
        except sqlite3.OperationalError: pass
    try: db.execute("ALTER TABLE topups ADD COLUMN method TEXT DEFAULT ''")
    except sqlite3.OperationalError: pass
    db.execute("UPDATE topups SET status='expired' WHERE status='pending' AND (method IS NULL OR method='')")
    try: db.execute("ALTER TABLE orders ADD COLUMN qty INTEGER DEFAULT 1")
    except sqlite3.OperationalError: pass

    db.execute("CREATE TABLE IF NOT EXISTS promos(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, amount REAL, max_uses INTEGER, used INTEGER DEFAULT 0, expires REAL, active INTEGER DEFAULT 1, created REAL)")
    db.execute("CREATE TABLE IF NOT EXISTS promo_uses(id INTEGER PRIMARY KEY AUTOINCREMENT, promo_id INTEGER, uid INTEGER, amount REAL, ts REAL, UNIQUE(promo_id, uid))")
    for _s in ("CREATE TABLE IF NOT EXISTS ratings(oid INTEGER PRIMARY KEY,uid INTEGER,stars INTEGER)",
               "CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,kind TEXT,ref INTEGER DEFAULT 0,amount REAL DEFAULT 0,title TEXT DEFAULT '',ts REAL,seen INTEGER DEFAULT 0)",
               "CREATE INDEX IF NOT EXISTS ix_notes_uid ON notes(uid,id)",
               "ALTER TABLE users ADD COLUMN lang_set INTEGER DEFAULT 0",
               "ALTER TABLE users ADD COLUMN cid INTEGER",
               "CREATE TABLE IF NOT EXISTS market(id INTEGER PRIMARY KEY AUTOINCREMENT, seller INTEGER, title TEXT, source TEXT, region TEXT, price REAL, descr TEXT DEFAULT '', secret TEXT, imgs TEXT, status TEXT DEFAULT 'pending', buyer INTEGER, created REAL, sold_at REAL)",
               "CREATE INDEX IF NOT EXISTS ix_market_status ON market(status)",
               "CREATE TABLE IF NOT EXISTS dc_ledger(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, text TEXT, h TEXT, ucents INTEGER, alts TEXT, direction TEXT, claimed_by TEXT)",
               "CREATE INDEX IF NOT EXISTS ix_ledger_ts ON dc_ledger(ts)",
               "ALTER TABLE dc_ledger ADD COLUMN code TEXT",
               "ALTER TABLE dc_ledger ADD COLUMN sender TEXT",
               "ALTER TABLE dc_ledger ADD COLUMN tx_ts REAL",
               "CREATE UNIQUE INDEX IF NOT EXISTS ux_ledger_code ON dc_ledger(code) WHERE code IS NOT NULL",
               "ALTER TABLE market ADD COLUMN game TEXT DEFAULT ''",
               "ALTER TABLE market ADD COLUMN level TEXT DEFAULT ''",
               "CREATE UNIQUE INDEX IF NOT EXISTS ux_users_cid ON users(cid) WHERE cid IS NOT NULL",
               "ALTER TABLE users ADD COLUMN phone TEXT DEFAULT ''",
               "ALTER TABLE users ADD COLUMN username TEXT DEFAULT ''",
               "ALTER TABLE users ADD COLUMN blocked INTEGER DEFAULT 0",
               "ALTER TABLE users ADD COLUMN frozen_until REAL DEFAULT 0",
               "ALTER TABLE users ADD COLUMN frozen_reason TEXT DEFAULT ''",
               "ALTER TABLE users ADD COLUMN joined TEXT",
               "ALTER TABLE orders ADD COLUMN game TEXT DEFAULT ''",
               "ALTER TABLE orders ADD COLUMN item TEXT DEFAULT ''",
               "ALTER TABLE ratings ADD COLUMN text TEXT DEFAULT ''",
               "ALTER TABLE ratings ADD COLUMN reply TEXT DEFAULT ''",
               "ALTER TABLE ratings ADD COLUMN ts TEXT",
               "ALTER TABLE ratings ADD COLUMN hid INTEGER DEFAULT 0",
               "ALTER TABLE orders ADD COLUMN dx_fields TEXT DEFAULT ''",
               "ALTER TABLE orders ADD COLUMN qty INTEGER DEFAULT 1",
           "ALTER TABLE orders ADD COLUMN wcost REAL DEFAULT 0",
           "ALTER TABLE orders ADD COLUMN src_tid INTEGER DEFAULT 0",
           "ALTER TABLE orders ADD COLUMN src_oid INTEGER DEFAULT 0",
           "ALTER TABLE orders ADD COLUMN src_sync INTEGER DEFAULT 0",
               "CREATE TABLE IF NOT EXISTS dxcat(product_id TEXT PRIMARY KEY,game_id TEXT,region TEXT,region_title TEXT,name TEXT,tab TEXT,emoji TEXT,price_usd REAL,fields TEXT,kind TEXT,sort INTEGER,qmin INTEGER,qmax INTEGER,active INTEGER DEFAULT 1)",
               "CREATE TABLE IF NOT EXISTS dxgames(game_id TEXT PRIMARY KEY,cat TEXT,q TEXT)",
               "CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT)",
               "CREATE TABLE IF NOT EXISTS catover(item_id TEXT PRIMARY KEY,name TEXT,price REAL,hidden INTEGER DEFAULT 0)",
               "CREATE TABLE IF NOT EXISTS catcust(id INTEGER PRIMARY KEY AUTOINCREMENT,game_id TEXT,region TEXT,tab TEXT,name TEXT,price REAL,sku TEXT DEFAULT '',hidden INTEGER DEFAULT 0)",
               "CREATE TABLE IF NOT EXISTS catregion(game_id TEXT,region TEXT,title TEXT,hidden INTEGER DEFAULT 0,PRIMARY KEY(game_id,region))",
               "CREATE TABLE IF NOT EXISTS gamehide(game_id TEXT PRIMARY KEY)",
               "CREATE TABLE IF NOT EXISTS rhash(h TEXT PRIMARY KEY,tid INTEGER)",
               "CREATE TABLE IF NOT EXISTS dxmap(item_id TEXT,region TEXT,product_id TEXT,PRIMARY KEY(item_id,region))",
               "ALTER TABLE orders ADD COLUMN dx_id TEXT DEFAULT ''",
               "ALTER TABLE orders ADD COLUMN nick TEXT DEFAULT ''",
               "ALTER TABLE topups ADD COLUMN method TEXT DEFAULT ''",
               "UPDATE topups SET status='expired' WHERE status='pending' AND (method IS NULL OR method='')"):
        try: db.execute(_s)
        except sqlite3.Error: pass
    try:   # eski ochiq matndagi akkaunt ma'lumotlarini shifrlaydi
        if _sec_keys():
            for _r in db.execute("SELECT id,secret FROM market WHERE secret IS NOT NULL AND secret!='' AND secret NOT LIKE 'enc1:%'").fetchall():
                db.execute("UPDATE market SET secret=? WHERE id=?", (sec_enc(_r["secret"]), _r["id"]))
    except sqlite3.Error as _e: logging.warning("market secret migratsiya: %r", _e)
    for _fn in _INIT_HOOKS: _fn(db)

def _path(tid):
    if tid == 0: return os.path.join(T.DATA_DIR, "data.db")   # platforma egasining eski bazasi (o'zgarmaydi)
    os.makedirs(T.TENANT_DIR, exist_ok=True)
    return os.path.join(T.TENANT_DIR, f"t{int(tid)}.db")
def conn(tid=None):
    """Mijozning baza ulanishi (birinchi chaqiruvda ochiladi va tuzilma yaratiladi)."""
    tid = T.current().id if tid is None else int(tid)
    c = _CONNS.get(tid)
    if c is not None: return c
    with _cl:
        c = _CONNS.get(tid)
        if c is not None: return c
        path = _path(tid)
        cloud.restore(path)
        with T.use(T.get(tid) or T.OWNER):   # yangi deploydan keyin zaxiradan tiklaydi (mijozning o'z boti va admin chati orqali)
            logging.warning("baza t%s: %s", tid, persist.restore(path))
        c = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        c.row_factory = sqlite3.Row
        _init(c)
        _CONNS[tid] = c
        return c
class _DB:
    """`D.db` — joriy mijozning ulanishiga yo'naltiruvchi proksi (eski kod o'zgarmasdan ishlaydi)."""
    def __getattr__(self, name): return getattr(conn(), name)
db = _DB()
def _heal():
    """Faqat `_l` ichida chaqiriladi. Barcha tranzaksiyalar `_l` ichida ochilib yopiladi, shuning uchun qulfni olgach ochiq tranzaksiya bo'lsa,
    u oldingi xato (COMMIT/ROLLBACK ga yetmagan) qoldig'i: bekor qilinadi, aks holda keyingi BEGIN "within a transaction" xatosi bilan hamma narsa to'xtab qolardi."""
    try:
        if db.in_transaction:
            logging.error("database: ochiq qolgan tranzaksiya topildi, ROLLBACK qilindi")
            db.execute("ROLLBACK")
    except sqlite3.Error: logging.exception("database: _heal")
def _begin():
    """BEGIN IMMEDIATE (faqat `_l` ichida)."""
    _heal(); db.execute("BEGIN IMMEDIATE")
def q(sql, a=()):
    with _l:
        _heal()
        return db.execute(sql, a)
def user(uid, name="", inviter=None):
    u = q("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        inv = q("SELECT id FROM users WHERE ref=?", (inviter,)).fetchone() if inviter else None
        inv = inv["id"] if inv and inv["id"] != uid else None
        q("INSERT INTO users(id,name,ref,invited_by,joined) VALUES(?,?,?,?,datetime('now'))", (uid, name, secrets.token_urlsafe(6).upper(), inv))
        u = q("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    return u
MAX_TOPUPS = 1   # javob berilmagan balans to'ldirish so'rovlari chegarasi
MAX_ORDERS = 3   # javob berilmagan buyurtmalar chegarasi
def _pending(uid, kind):
    """kind='topup' yoki 'order': mijozda javob berilmagan so'rovlar soni. Eski to'lovlar 12 soatdan keyin o'zi yopiladi."""
    db.execute("UPDATE topups SET status='expired' WHERE status='pending' AND ts < datetime('now','-12 hours') AND id NOT IN (SELECT tid FROM rhash)")   # cheki yuborilgan to'lov admin qarorigacha yopilmaydi
    if kind == "topup": return db.execute("SELECT COUNT(*) FROM topups WHERE uid=? AND status='pending'", (uid,)).fetchone()[0]
    return db.execute("SELECT COUNT(*) FROM orders WHERE uid=? AND status IN ('pending','processing')", (uid,)).fetchone()[0]
def has_pending(uid, kind="topup"):
    with _l: return _pending(uid, kind) >= (MAX_TOPUPS if kind == "topup" else MAX_ORDERS)
def buy(uid, title, pid, price, game="", item="", fields="", qty=1, reward=None):
    """Atomik: -1 = tasdiqlanmagan so'rov bor, -2 = xuddi shu buyurtma hozirgina berilgan, None = mablag' yetarli emas, aks holda buyurtma raqami."""
    with _l:
        _begin()
        if _pending(uid, "order") >= MAX_ORDERS:
            db.execute("ROLLBACK"); return -1
        if db.execute("SELECT 1 FROM orders WHERE uid=? AND title=? AND pid=? AND price=? AND status!='cancelled' AND ts > datetime('now','-15 seconds')", (uid, title, pid, price)).fetchone():
            db.execute("ROLLBACK"); return -2   # xuddi shu buyurtma hozirgina yuborilgan (ikki marta bosish / VPN takrori)
        if reward:   # do'stlar aksiyasi: bepul buyurtma (qulf ichida, ikki marta olib bo'lmaydi)
            if _rw(uid, *reward)["avail"] <= 0:
                db.execute("ROLLBACK"); return -3
            price = 0.0
        r = db.execute("UPDATE users SET balance=balance-?,spent=spent+? WHERE id=? AND balance>=?", (price, price, uid, price))
        if r.rowcount == 0:
            db.execute("ROLLBACK"); return None
        oid = db.execute("INSERT INTO orders(uid,title,pid,price,game,item,dx_fields,qty) VALUES(?,?,?,?,?,?,?,?)", (uid, title, pid, price, game, item, fields, qty)).lastrowid
        if price: db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (uid, title, -price))
        if reward: db.execute("INSERT INTO rewards(uid,oid) VALUES(?,?)", (uid, oid))
        db.execute("COMMIT"); return oid
def add_topup(uid, amount, method):
    """Atomik: -1 = tasdiqlanmagan so'rov bor, aks holda so'rov raqami."""
    with _l:
        _begin()
        if _pending(uid, "topup") >= MAX_TOPUPS:
            db.execute("ROLLBACK"); return -1
        tid = db.execute("INSERT INTO topups(uid,amount,method) VALUES(?,?,?)", (uid, amount, method)).lastrowid
        db.execute("COMMIT"); return tid
def cancel_order(oid):
    """Buyurtmani rad etadi va pulni mijozga qaytaradi (faqat 'pending' bo'lsa, ikki marta qaytarilmaydi)."""
    with _l:
        _begin()
        o = db.execute("SELECT * FROM orders WHERE id=? AND status IN ('pending','processing')", (oid,)).fetchone()
        if not o:
            db.execute("ROLLBACK"); return None
        db.execute("UPDATE orders SET status='cancelled' WHERE id=?", (oid,))
        db.execute("UPDATE users SET balance=balance+?, spent=MAX(spent-?,0) WHERE id=?", (o["price"], o["price"], o["uid"]))
        if o["price"]: db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (o["uid"], "Refund", o["price"]))
        db.execute("COMMIT")
        return o
def approve_topup(tid, pct):
    """Faqat 'pending' bo'lsa — bitta to'lov ikki marta qabul qilinmaydi."""
    with _l:
        _begin()
        t = db.execute("SELECT * FROM topups WHERE id=? AND status='pending'", (tid,)).fetchone()
        if not t:
            db.execute("ROLLBACK"); return None
        db.execute("UPDATE topups SET status='done' WHERE id=?", (tid,))
        db.execute("UPDATE users SET balance=balance+? WHERE id=?", (t["amount"], t["uid"]))
        db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (t["uid"], "Top up", t["amount"]))
        u = db.execute("SELECT * FROM users WHERE id=?", (t["uid"],)).fetchone()
        if u["invited_by"] and not u["paid"]:  # bonus faqat birinchi to'lovda
            b = round(t["amount"] * pct / 100, 2)
            db.execute("UPDATE users SET balance=balance+?,bonus=bonus+? WHERE id=?", (b, b, u["invited_by"]))
            db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (u["invited_by"], "Referral bonus", b))
        db.execute("UPDATE users SET paid=1 WHERE id=?", (t["uid"],))
        db.execute("COMMIT"); return t

def dx_get(item_id, region):
    r = q("SELECT product_id FROM dxmap WHERE item_id=? AND region=?", (item_id, region or "")).fetchone()
    return r["product_id"] if r else None
def dx_set(item_id, region, product_id):
    q("INSERT OR REPLACE INTO dxmap(item_id,region,product_id) VALUES(?,?,?)", (item_id, region or "", product_id))
def dx_count():
    return q("SELECT COUNT(*) c FROM dxmap").fetchone()["c"]
def dx_attach(oid, dx_id):
    return q("UPDATE orders SET status='processing', dx_id=? WHERE id=? AND status='pending'", (dx_id, oid)).rowcount
def order_finish(oid):
    """'pending' yoki 'processing' bo'lsa 'done' qiladi; ikki marta bajarilmaydi."""
    return q("UPDATE orders SET status='done' WHERE id=? AND status IN ('pending','processing')", (oid,)).rowcount

def dxcat_replace(game_id, rows):
    with _l:
        _begin()
        db.execute("UPDATE dxcat SET active=0 WHERE game_id=?", (game_id,))
        for r in rows:
            ex = db.execute("SELECT game_id, active FROM dxcat WHERE product_id=?", (r[0],)).fetchone()
            if ex and ex["active"] and ex["game_id"] != game_id: continue   # mahsulot boshqa o'yinga tegishli: ustidan yozmaymiz
            db.execute("INSERT OR REPLACE INTO dxcat(product_id,game_id,region,region_title,name,tab,emoji,price_usd,fields,kind,sort,qmin,qmax,active) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1)", r)
        db.execute("COMMIT")
def dxcat_items(game_id):
    return q("SELECT * FROM dxcat WHERE game_id=? AND active=1 ORDER BY region, tab, sort, name", (game_id,)).fetchall()
def dxcat_get(product_id):
    return q("SELECT * FROM dxcat WHERE product_id=? AND active=1", (product_id,)).fetchone()
def dxcat_any(game_id, region):
    return (q("SELECT * FROM dxcat WHERE game_id=? AND region=? AND active=1 LIMIT 1", (game_id, region or "")).fetchone()
            or q("SELECT * FROM dxcat WHERE game_id=? AND active=1 LIMIT 1", (game_id,)).fetchone())
def dxcat_game_ids():
    return [r[0] for r in q("SELECT DISTINCT game_id FROM dxcat WHERE active=1").fetchall()]
def dxgame_get(game_id):
    return q("SELECT * FROM dxgames WHERE game_id=?", (game_id,)).fetchone()
def dxgame_set(game_id, cat, qq):
    q("INSERT OR REPLACE INTO dxgames(game_id,cat,q) VALUES(?,?,?)", (game_id, cat, qq))

def rhash_get(h):
    r = q("SELECT tid FROM rhash WHERE h=?", (h,)).fetchone()
    return r["tid"] if r else None
def rhash_add(h, tid):
    q("INSERT OR IGNORE INTO rhash(h,tid) VALUES(?,?)", (h, tid))

def snapshot(path):
    """Bazaning izchil nusxasini fayl sifatida saqlaydi (zaxira uchun)."""
    with _l:
        dst = sqlite3.connect(path)
        try: db.backup(dst)
        finally: dst.close()

def cloud_sync():
    """master.db va barcha ochilgan bazalarni bulutga yuklaydi (o'zgarganlarini)."""
    items = [(os.path.basename(T.MASTER_PATH), T._m, T._ml)] + [(os.path.basename(_path(i)), c, _l) for i, c in list(_CONNS.items())]
    for name, c, lock in items:
        try: cloud.push(name, c, lock)
        except Exception: logging.exception("cloud push %s", name)

def set_get(k, default=None):
    r = q("SELECT v FROM settings WHERE k=?", (k,)).fetchone()
    return r["v"] if r else default
def ov_all(): return q("SELECT * FROM catover").fetchall()
def cust_all(): return q("SELECT * FROM catcust ORDER BY id").fetchall()
def reg_all(): return q("SELECT * FROM catregion").fetchall()
def info_get(gid): return q("SELECT pos,txt,ver,(img IS NOT NULL) AS has FROM gameinfo WHERE game_id=? ORDER BY pos", (gid,)).fetchall()
def info_img(gid, pos):
    r = q("SELECT img,ver FROM gameinfo WHERE game_id=? AND pos=?", (gid, pos)).fetchone()
    return (r["img"], r["ver"]) if r else None
def info_set(gid, blocks):
    import time as _t
    ver = int(_t.time() * 1000)
    with _l:
        _begin()
        try:
            db.execute("DELETE FROM gameinfo WHERE game_id=?", (gid,))
            for i, (txt, img) in enumerate(blocks): db.execute("INSERT INTO gameinfo(game_id,pos,img,txt,ver) VALUES(?,?,?,?,?)", (gid, i, img, txt, ver))
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK"); raise
def auto_all(banned=False):
    rows = q("SELECT * FROM autogames").fetchall()
    return rows if banned else [r for r in rows if not r["banned"]]
def auto_get(gid): return q("SELECT * FROM autogames WHERE game_id=? AND banned=0", (gid,)).fetchone()
def auto_set(gid, name, cats):
    import json as _j
    q("INSERT INTO autogames(game_id,name,cats) VALUES(?,?,?) ON CONFLICT(game_id) DO UPDATE SET name=excluded.name, cats=excluded.cats", (gid, name, _j.dumps(cats)))
def auto_ban(gid):
    q("UPDATE autogames SET banned=1 WHERE game_id=?", (gid,)); q("UPDATE dxcat SET active=0 WHERE game_id=?", (gid,))
def tabmv_all(): return {r["item_id"]: r["tab"] for r in q("SELECT * FROM cattab").fetchall()}
def tabren_all(): return q("SELECT * FROM cattabname").fetchall()
def ghide_all(): return {r["game_id"] for r in q("SELECT game_id FROM gamehide").fetchall()}
def admin_apply(gid, edits, adds, dels, regions, hide_game, settings, tabren=None):
    """Admin o'zgartirishlarini bitta tranzaksiyada saqlaydi."""
    with _l:
        _begin()
        try:
            for e in edits:
                iid = e["id"]
                if iid.startswith("c") and iid[1:].isdigit():
                    row = db.execute("SELECT * FROM catcust WHERE id=? AND game_id=?", (int(iid[1:]), gid)).fetchone()
                    if row:
                        price = row["price"] if e.get("reset") or "price" not in e else e["price"]
                        db.execute("UPDATE catcust SET name=?, price=?, hidden=? WHERE id=?", (e.get("name") or row["name"], price, int(e["hidden"]) if "hidden" in e else row["hidden"], row["id"]))
                        if e.get("tab"): db.execute("UPDATE catcust SET tab=? WHERE id=?", (e["tab"], row["id"]))
                else:
                    cur = db.execute("SELECT * FROM catover WHERE item_id=?", (iid,)).fetchone()
                    name = e["name"] if "name" in e else (cur["name"] if cur else None)
                    price = None if e.get("reset") else (e["price"] if "price" in e else (cur["price"] if cur else None))
                    hidden = int(e["hidden"]) if "hidden" in e else (cur["hidden"] if cur else 0)
                    if name is None and price is None and not hidden: db.execute("DELETE FROM catover WHERE item_id=?", (iid,))
                    else: db.execute("INSERT OR REPLACE INTO catover(item_id,name,price,hidden) VALUES(?,?,?,?)", (iid, name, price, hidden))
                    if e.get("tab"):   # bo'limga ko'chirish (Donatix qayta sinxronlansa ham saqlanadi)
                        if e["tab"] == e.get("tab0"): db.execute("DELETE FROM cattab WHERE item_id=?", (iid,))
                        else: db.execute("INSERT OR REPLACE INTO cattab(item_id,tab) VALUES(?,?)", (iid, e["tab"]))
            for a in adds: db.execute("INSERT INTO catcust(game_id,region,tab,name,price,sku,hidden) VALUES(?,?,?,?,?,?,?)", (gid, a["region"], a["tab"], a["name"], a["price"], a["sku"], a["hidden"]))
            for c in dels: db.execute("DELETE FROM catcust WHERE id=? AND game_id=?", (c, gid))
            for rg in regions: db.execute("INSERT OR REPLACE INTO catregion(game_id,region,title,hidden) VALUES(?,?,?,?)", (gid, rg["region"], rg["title"], rg["hidden"]))
            if hide_game is True: db.execute("INSERT OR IGNORE INTO gamehide(game_id) VALUES(?)", (gid,))
            elif hide_game is False: db.execute("DELETE FROM gamehide WHERE game_id=?", (gid,))
            for tr in (tabren or []):   # bo'lim nomini o'zgartirish
                new = tr["to"]
                for t0 in tr["origs"]:
                    if t0 == new: db.execute("DELETE FROM cattabname WHERE game_id=? AND old=?", (gid, t0))
                    else: db.execute("INSERT OR REPLACE INTO cattabname(game_id,old,new) VALUES(?,?,?)", (gid, t0, new))
                for iid in tr["ids"]:
                    db.execute("UPDATE cattab SET tab=? WHERE item_id=? AND tab=?", (new, iid, tr["from"]))
                db.execute("UPDATE catcust SET tab=? WHERE game_id=? AND tab=?", (new, gid, tr["from"]))
            for k, v in settings.items(): db.execute("INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)", (k, str(v)))
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK"); raise

def icon_set(gid, url): q("INSERT INTO gameicon(game_id,url) VALUES(?,?) ON CONFLICT(game_id) DO UPDATE SET url=excluded.url", (gid, url))
def icon_get(gid):
    r = q("SELECT url FROM gameicon WHERE game_id=?", (gid,)).fetchone()
    return r["url"] if r else None

# ---------- ADMIN PANEL PIN / BIOMETRIK QULF ----------
def _pinh(pin, salt): return hashlib.sha256((salt + pin).encode()).hexdigest()
def pin_get(): return q("SELECT * FROM adminlock WHERE id=1").fetchone()
def pin_set(pin):
    salt = secrets.token_hex(16); h = _pinh(pin, salt)
    if q("SELECT 1 FROM adminlock WHERE id=1").fetchone():
        q("UPDATE adminlock SET pin_hash=?, salt=?, fails=0, lock_until=0 WHERE id=1", (h, salt))
    else:
        q("INSERT INTO adminlock(id,pin_hash,salt) VALUES(1,?,?)", (h, salt))
def pin_check(pin):
    """'ok' | 'bad' | 'nopin' | 'locked' qaytaradi. 5 marta xato -> 5 daqiqa qulflanadi (PIN'ni taxmin qilishdan himoya)."""
    r = pin_get()
    if not r or not r["pin_hash"]: return "nopin"
    if time.time() < (r["lock_until"] or 0): return "locked"
    if _pinh(pin, r["salt"]) == r["pin_hash"]:
        q("UPDATE adminlock SET fails=0, lock_until=0 WHERE id=1"); return "ok"
    fails = (r["fails"] or 0) + 1
    lu = time.time() + 300 if fails >= 5 else 0
    q("UPDATE adminlock SET fails=?, lock_until=? WHERE id=1", (fails, lu))
    return "locked" if lu else "bad"

# ---------- SHUBHALI FAOLIYAT ----------
def alert_add(uid, kind, detail):
    q("INSERT INTO alerts(uid,kind,detail) VALUES(?,?,?)", (uid, kind, detail))
def alerts_list(limit=100, unseen_only=False):
    w = "WHERE seen=0" if unseen_only else ""
    return q(f"SELECT * FROM alerts {w} ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
def alerts_mark_seen(aid): q("UPDATE alerts SET seen=1 WHERE id=?", (aid,))
def alerts_count_unseen(): return q("SELECT COUNT(*) c FROM alerts WHERE seen=0").fetchone()["c"]

# ---------- Saqlangan o'yinchi ID lari (oxirgi 7 kun) ----------
SAVED_DAYS = 7
SAVED_MAX = 30     # har o'yin uchun xavfsizlik chegarasi
def save_id(uid, game_id, pid, fields, region="", nick=""):
    """Buyurtma muvaffaqiyatli o'tgach chaqiriladi. Bir xil ID qayta ishlatilsa tepaga ko'tariladi; 7 kundan eskilari o'chadi."""
    import time as _t
    pid = str(pid)[:80]
    q("INSERT INTO savedids(uid,game_id,pid,fields,region,nick,ts) VALUES(?,?,?,?,?,?,?) "
      "ON CONFLICT(uid,game_id,pid) DO UPDATE SET fields=excluded.fields, region=excluded.region, "
      "nick=CASE WHEN excluded.nick!='' THEN excluded.nick ELSE savedids.nick END, ts=excluded.ts",
      (uid, game_id, pid, fields, region or "", (nick or "")[:40], _t.time()))
    q("DELETE FROM savedids WHERE uid=? AND ts<?", (uid, _t.time() - SAVED_DAYS * 86400))
    q("DELETE FROM savedids WHERE uid=? AND game_id=? AND pid NOT IN "
      "(SELECT pid FROM savedids WHERE uid=? AND game_id=? ORDER BY ts DESC LIMIT ?)", (uid, game_id, uid, game_id, SAVED_MAX))
def update_saved_nick(uid, game_id, pid, nick):
    """Tarixdagi (saqlangan) ID nikini yangilaydi. Vaqtiga tegmaydi: ro'yxat tartibi o'zgarmaydi."""
    q("UPDATE savedids SET nick=? WHERE uid=? AND game_id=? AND pid=?", (str(nick)[:40], uid, game_id, str(pid)[:80]))
def saved_ids(uid, game_id=None):
    """Oxirgi 7 kundagi ID lar: bitta o'yin uchun yoki (game_id=None) hamma o'yinlar bo'yicha."""
    import time as _t
    cut = _t.time() - SAVED_DAYS * 86400
    if game_id:
        return q("SELECT game_id,pid,fields,region,nick,ts FROM savedids WHERE uid=? AND game_id=? AND ts>=? ORDER BY ts DESC LIMIT ?", (uid, game_id, cut, SAVED_MAX)).fetchall()
    return q("SELECT game_id,pid,fields,region,nick,ts FROM savedids WHERE uid=? AND ts>=? ORDER BY ts DESC LIMIT 40", (uid, cut)).fetchall()
def id_buys(uid, game, pid):
    """Shu ID ga oxirgi 7 kunda berilgan buyurtmalar (bekor qilinganlari hisobga olinmaydi)."""
    return q("SELECT item,title FROM orders WHERE uid=? AND pid=? AND game=? AND status!='cancelled' AND ts>=datetime('now','-7 days') ORDER BY id DESC LIMIT 30", (uid, str(pid), game)).fetchall()
def del_saved(uid, game_id, pid):
    q("DELETE FROM savedids WHERE uid=? AND game_id=? AND pid=?", (uid, game_id, str(pid)))

# ---------- Do'stlar aksiyasi hisobi ----------
def _rw(uid, need, paid_only=False, repeat=True):
    """Qulfsiz hisob (buy() ichida ishlatiladi). have = taklif qilingan do'stlar, claimed = olingan sovg'alar
    (bekor qilingan buyurtma hisobga olinmaydi — sovg'a qaytadi)."""
    have = db.execute("SELECT COUNT(*) FROM users WHERE invited_by=? AND COALESCE(phone,'')!=''" + (" AND paid=1" if paid_only else ""), (uid,)).fetchone()[0]
    claimed = db.execute("SELECT COUNT(*) FROM rewards r JOIN orders o ON o.id=r.oid WHERE r.uid=? AND o.status!='cancelled'", (uid,)).fetchone()[0]
    need = max(1, int(need))
    earned = have // need if repeat else min(1, have // need)
    avail = max(0, earned - claimed)
    done = (not repeat) and claimed >= 1
    prog = need if (avail > 0 or done) else max(0, min(need - 1, have - claimed * need)) if repeat else min(need - 1, have)
    return {"have": have, "claimed": claimed, "avail": avail, "prog": prog, "done": done}
def reward_status(uid, need, paid_only=False, repeat=True):
    with _l: return _rw(uid, need, paid_only, repeat)

# ---------- Yordam (murojaatlar): mijoz <-> admin, admin kimligi ko'rinmaydi ----------
SUP_MAX_OPEN = 5      # bitta mijozda bir vaqtda ochiq murojaatlar soni
SUP_MAX_LEN = 2000
def tk_new(uid, text):
    """Yangi murojaat. -1 = ochiq murojaatlar juda ko'p."""
    now = time.time()
    with _l:
        _begin()
        if db.execute("SELECT COUNT(*) FROM tickets WHERE uid=? AND closed=0", (uid,)).fetchone()[0] >= SUP_MAX_OPEN:
            db.execute("ROLLBACK"); return -1
        tid = db.execute("INSERT INTO tickets(uid,ts,upd,last_from,a_unread) VALUES(?,?,?,'u',1)", (uid, now, now)).lastrowid
        db.execute("INSERT INTO tmsgs(tid,frm,text,ts) VALUES(?,?,?,?)", (tid, "u", text, now))
        db.execute("COMMIT"); return tid
def tk_add(tid, frm, text, uid=None):
    """frm='u': murojaat egasi (uid tekshiriladi; yopiq bo'lsa qayta ochiladi). frm='a': admin.
    Qaytaradi: murojaat egasining uid; None = topilmadi / egasi emas; -1 = ochiq murojaatlar limiti."""
    now = time.time()
    with _l:
        _begin()
        t = db.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
        if not t or (frm == "u" and t["uid"] != uid):
            db.execute("ROLLBACK"); return None
        if frm == "u":
            if t["closed"] and db.execute("SELECT COUNT(*) FROM tickets WHERE uid=? AND closed=0", (uid,)).fetchone()[0] >= SUP_MAX_OPEN:
                db.execute("ROLLBACK"); return -1
            db.execute("UPDATE tickets SET closed=0, upd=?, last_from='u', a_unread=a_unread+1 WHERE id=?", (now, tid))
        else:
            db.execute("UPDATE tickets SET closed=0, upd=?, last_from='a', u_unread=u_unread+1, a_unread=0 WHERE id=?", (now, tid))
        db.execute("INSERT INTO tmsgs(tid,frm,text,ts) VALUES(?,?,?,?)", (tid, frm, text, now))
        db.execute("COMMIT"); return t["uid"]
def tk_last_id(tid):
    return q("SELECT MAX(id) FROM tmsgs WHERE tid=?", (tid,)).fetchone()[0]
def tk_set_voice(mid, fid):
    q("UPDATE tmsgs SET fid=? WHERE id=?", (fid, mid))
def tk_voice(mid):
    return q("SELECT m.fid, t.uid FROM tmsgs m JOIN tickets t ON t.id=m.tid WHERE m.id=? AND m.fid IS NOT NULL", (mid,)).fetchone()
def tk_drop_msg(tid, mid):
    """Telegramga yuborilmagan ovozli xabarni o'chiradi (bo'sh qolgan murojaat ham o'chadi)."""
    q("DELETE FROM tmsgs WHERE id=?", (mid,))
    q("DELETE FROM tickets WHERE id=? AND NOT EXISTS(SELECT 1 FROM tmsgs WHERE tid=?)", (tid, tid))
def tk_close(tid):
    """Yopadi. Qaytaradi: egasining uid yoki None (topilmadi / allaqachon yopiq)."""
    with _l:
        _begin()
        t = db.execute("SELECT uid FROM tickets WHERE id=? AND closed=0", (tid,)).fetchone()
        if not t:
            db.execute("ROLLBACK"); return None
        db.execute("UPDATE tickets SET closed=1, a_unread=0 WHERE id=?", (tid,))
        db.execute("COMMIT"); return t["uid"]
_TK_LAST = "(SELECT text FROM tmsgs WHERE tid=t.id ORDER BY id DESC LIMIT 1) AS last"
def tk_list_user(uid):
    return q(f"SELECT t.*, {_TK_LAST} FROM tickets t WHERE t.uid=? ORDER BY t.upd DESC LIMIT 50", (uid,)).fetchall()
def tk_list_admin():
    return q(f"SELECT t.*, {_TK_LAST}, u.name AS uname, u.username AS uusername FROM tickets t LEFT JOIN users u ON u.id=t.uid "
             "ORDER BY (t.a_unread>0) DESC, t.closed ASC, t.upd DESC LIMIT 100").fetchall()
# ---------- Ilova ichidagi bildirishnomalar ----------
NOTE_KEEP = 100   # har bir foydalanuvchida oxirgi shuncha yozuv saqlanadi
def note_add(uid, kind, ref=0, amount=0, title=""):
    q("INSERT INTO notes(uid,kind,ref,amount,title,ts) VALUES(?,?,?,?,?,?)", (uid, kind, int(ref or 0), float(amount or 0), str(title or "")[:200], time.time()))
    q("DELETE FROM notes WHERE uid=? AND id NOT IN (SELECT id FROM notes WHERE uid=? ORDER BY id DESC LIMIT ?)", (uid, uid, NOTE_KEEP))
def note_list(uid):
    return [dict(x) for x in q("SELECT id,kind,ref,amount,title,ts,seen FROM notes WHERE uid=? ORDER BY id DESC LIMIT 50", (uid,)).fetchall()]
def note_unread(uid):
    return q("SELECT COUNT(*) FROM notes WHERE uid=? AND seen=0", (uid,)).fetchone()[0]
def note_seen(uid, last):
    """Faqat mijoz ko'rgan yozuvlargacha (id <= last): orada kelgani o'qilmagan bo'lib qoladi."""
    q("UPDATE notes SET seen=1 WHERE uid=? AND id<=?", (uid, int(last)))
def tk_unread_user(uid):
    return q("SELECT COALESCE(SUM(u_unread),0) FROM tickets WHERE uid=?", (uid,)).fetchone()[0]
def tk_unread_admin():
    return q("SELECT COALESCE(SUM(a_unread),0) FROM tickets").fetchone()[0]
def tk_get(tid, uid=None):
    """(murojaat, xabarlar). uid berilsa — mijoz (faqat o'ziniki, o'qilmagan belgisi tozalanadi); uid=None — admin."""
    t = q("SELECT t.*, u.name AS uname, u.username AS uusername FROM tickets t LEFT JOIN users u ON u.id=t.uid WHERE t.id=?", (tid,)).fetchone()
    if not t or (uid is not None and t["uid"] != uid): return None
    q("UPDATE tickets SET " + ("u_unread" if uid is not None else "a_unread") + "=0 WHERE id=?", (tid,))
    msgs = q("SELECT id, frm, text, ts, fid FROM (SELECT * FROM tmsgs WHERE tid=? ORDER BY id DESC LIMIT 150) ORDER BY id", (tid,)).fetchall()
    return t, msgs

# ---------- PROMOKODLAR ----------
# Admin yaratadi: kod, necha marta ishlatilishi (max_uses), muddati (expires) va nima berishi (amount, TJS balansga).
# Mijoz faqat kodni yozadi. Bir mijoz bitta kodni faqat bir marta ishlata oladi.
def promo_create(code, amount, max_uses, expires):
    """None = bu kod allaqachon bor, aks holda promokod raqami."""
    with _l:
        if db.execute("SELECT 1 FROM promos WHERE code=?", (code,)).fetchone(): return None
        return db.execute("INSERT INTO promos(code,amount,max_uses,expires,created) VALUES(?,?,?,?,?)", (code, amount, max_uses, expires, time.time())).lastrowid
def promo_list():
    return db.execute("SELECT * FROM promos ORDER BY id DESC LIMIT 200").fetchall()
def promo_users(pid):
    return db.execute("SELECT pu.uid, pu.ts, pu.amount, u.name, u.username FROM promo_uses pu LEFT JOIN users u ON u.id=pu.uid WHERE pu.promo_id=? ORDER BY pu.id DESC LIMIT 100", (pid,)).fetchall()
def promo_toggle(pid, active):
    with _l: return db.execute("UPDATE promos SET active=? WHERE id=?", (1 if active else 0, pid)).rowcount
def promo_delete(pid):
    with _l:
        db.execute("DELETE FROM promo_uses WHERE promo_id=?", (pid,))
        return db.execute("DELETE FROM promos WHERE id=?", (pid,)).rowcount
def promo_redeem(uid, code):
    """Atomik. Qaytaradi (holat, summa): ok / notfound / off / expired / used_up / already."""
    now = time.time()
    with _l:
        _begin()
        try:
            p = db.execute("SELECT * FROM promos WHERE code=?", (code,)).fetchone()
            if not p: db.execute("ROLLBACK"); return "notfound", 0
            if not p["active"]: db.execute("ROLLBACK"); return "off", 0
            if p["expires"] and now > p["expires"]: db.execute("ROLLBACK"); return "expired", 0
            if p["used"] >= p["max_uses"]: db.execute("ROLLBACK"); return "used_up", 0
            if db.execute("SELECT 1 FROM promo_uses WHERE promo_id=? AND uid=?", (p["id"], uid)).fetchone(): db.execute("ROLLBACK"); return "already", 0
            db.execute("INSERT INTO promo_uses(promo_id,uid,amount,ts) VALUES(?,?,?,?)", (p["id"], uid, p["amount"], now))
            db.execute("UPDATE promos SET used=used+1 WHERE id=?", (p["id"],))
            db.execute("UPDATE users SET balance=balance+? WHERE id=?", (p["amount"], uid))
            db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (uid, "Promo " + p["code"], p["amount"]))
            db.execute("COMMIT"); return "ok", p["amount"]
        except BaseException:
            try: db.execute("ROLLBACK")
            except Exception as _e: logging.getLogger("donat").warning("e'tiborsiz xato: %r", _e)
            raise

def tn_price_apply(edits):
    """Mijozning sotuv narxlari: [(mahsulot_id, narx yoki None=standartga qaytarish)]. Atomik."""
    with _l:
        _begin()
        try:
            for iid, p in edits:
                if p is None: db.execute("DELETE FROM catover WHERE item_id=?", (iid,))
                else: db.execute("INSERT OR REPLACE INTO catover(item_id,name,price,hidden) VALUES(?,NULL,?,0)", (iid, p))
            db.execute("COMMIT")
        except Exception:
            db.execute("ROLLBACK"); raise

def buy_wholesale(uid, title, pid, price, game, item, fields, qty, src_tid, src_oid):
    """Mijoz (tenant) buyurtmasi platforma egasi bazasida oddiy xarid kabi yoziladi: mijozning DIAVEX SHOP balansidan yechiladi.
    Javob: buyurtma raqami yoki None (mablag' yetmaydi). Navbat chegarasi va takror himoyasi yo'q: bitta mijozda ko'p xaridorlar bor."""
    with _l:
        _begin()
        try:
            if db.execute("UPDATE users SET balance=balance-?,spent=spent+? WHERE id=? AND balance>=?", (price, price, uid, price)).rowcount == 0:
                db.execute("ROLLBACK"); return None
            oid = db.execute("INSERT INTO orders(uid,title,pid,price,game,item,dx_fields,qty,src_tid,src_oid) VALUES(?,?,?,?,?,?,?,?,?,?)",
                             (uid, title, pid, price, game, item, fields, qty, src_tid, src_oid)).lastrowid
            if price: db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (uid, title, -price))
            db.execute("COMMIT"); return oid
        except BaseException:
            try: db.execute("ROLLBACK")
            except Exception as _e: logging.getLogger("donat").warning("e'tiborsiz xato: %r", _e)
            raise
def credit(uid, amount, title):
    """Foydalanuvchi balansiga qo'shadi/ayiradi (atomik). Yangi balans yoki None (yetmaydi / foydalanuvchi yo'q)."""
    with _l:
        _begin()
        if db.execute("UPDATE users SET balance=balance+? WHERE id=? AND balance+?>=0", (amount, uid, amount)).rowcount == 0:
            db.execute("ROLLBACK"); return None
        db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (uid, title, amount))
        nb = db.execute("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()[0]
        db.execute("COMMIT"); return nb

# ---------- DC (Dushanbe City) avto-to'ldirish: noyob summali buyurtmalar ----------
DC_TTL = 15 * 60
def dc_expire():
    return q("UPDATE dc_orders SET status='expired' WHERE status='pending' AND expires_at<?", (time.time(),)).rowcount
def dc_create(uid, base):
    """Noyob summa beradi (base+0.01..0.09). Shu mijozning ochiq buyurtmasi bo'lsa, o'shani qaytaradi. None = band."""
    import random
    base = int(base); now = time.time()
    with _l:
        _begin()
        db.execute("UPDATE dc_orders SET status='expired' WHERE status='pending' AND expires_at<?", (now,))
        o = db.execute("SELECT * FROM dc_orders WHERE user_id=? AND status='pending'", (uid,)).fetchone()
        if o and o["base_amount"] == base:
            db.execute("COMMIT"); return o
        if o: db.execute("UPDATE dc_orders SET status='cancelled' WHERE id=?", (o["id"],))
        taken = {r[0] for r in db.execute("SELECT ucents FROM dc_orders WHERE status='pending'")}
        free = [base * 100 + c for c in range(1, 10) if base * 100 + c not in taken]
        if not free:
            db.execute("COMMIT"); return None
        uc = random.choice(free)
        i = db.execute("INSERT INTO dc_orders(user_id,base_amount,unique_amount,ucents,created_at,expires_at) VALUES(?,?,?,?,?,?)", (uid, base, uc / 100, uc, now, now + DC_TTL)).lastrowid
        o = db.execute("SELECT * FROM dc_orders WHERE id=?", (i,)).fetchone()
        db.execute("COMMIT"); return o
def dc_cancel_user(uid):
    q("UPDATE dc_orders SET status='cancelled' WHERE user_id=? AND status='pending'", (uid,))
def dc_pay(ucents, pct):
    """('paid', order) | ('dup', order) | ('late', order) | (None, None). Avval buyurtma yopiladi, keyin base_amount qo'shiladi (bitta tranzaksiya)."""
    now = time.time()
    with _l:
        _begin()
        db.execute("UPDATE dc_orders SET status='expired' WHERE status='pending' AND expires_at<?", (now,))
        o = db.execute("SELECT * FROM dc_orders WHERE ucents=? AND status='pending'", (ucents,)).fetchone()
        if not o:
            last = db.execute("SELECT * FROM dc_orders WHERE ucents=? ORDER BY id DESC LIMIT 1", (ucents,)).fetchone()
            db.execute("COMMIT")
            if last and last["status"] == "paid" and now - (last["paid_at"] or 0) < 3600: return "dup", last
            if last and last["status"] in ("expired", "cancelled") and now - last["expires_at"] < 86400: return "late", last
            return None, None
        if not db.execute("UPDATE dc_orders SET status='paid', paid_at=? WHERE id=? AND status='pending'", (now, o["id"])).rowcount:
            db.execute("ROLLBACK"); return "dup", o
        amt, uid = o["base_amount"], o["user_id"]
        db.execute("INSERT INTO topups(uid,amount,status,method) VALUES(?,?,'done','dc')", (uid, amt))
        db.execute("UPDATE users SET balance=balance+? WHERE id=?", (amt, uid))
        db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (uid, "Top up", amt))
        u = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if u and u["invited_by"] and not u["paid"]:
            b = round(amt * pct / 100, 2)
            db.execute("UPDATE users SET balance=balance+?,bonus=bonus+? WHERE id=?", (b, b, u["invited_by"]))
            db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (u["invited_by"], "Referral bonus", b))
        db.execute("UPDATE users SET paid=1 WHERE id=?", (uid,))
        db.execute("COMMIT"); return "paid", o

# ---------- Mijoz ommaviy raqami (10000001 dan; admin = 10000001) ----------
CID_START = 10000001
def cid(uid):
    """Mijozning ommaviy ID si. Yo'q bo'lsa, keyingisini beradi (admin har doim 10000001). Telegram ID yashirin qoladi."""
    import config as C
    with _l:
        r = db.execute("SELECT cid FROM users WHERE id=?", (uid,)).fetchone()
        if not r: return uid
        if r["cid"]: return r["cid"]
        _begin()
        if uid == C.ADMIN_ID and not db.execute("SELECT 1 FROM users WHERE cid=?", (CID_START,)).fetchone(): n = CID_START
        else: n = max(db.execute("SELECT COALESCE(MAX(cid),0) FROM users").fetchone()[0], CID_START) + 1
        db.execute("UPDATE users SET cid=? WHERE id=?", (n, uid))
        db.execute("COMMIT"); return n

# ---------- Akkaunt bozori (mijozlar bir-biriga akkaunt sotadi) ----------
def mk_add(uid, title, source, region, price, descr, secret, imgs, game="", level=""):
    with _l:
        if db.execute("SELECT COUNT(*) FROM market WHERE seller=? AND status IN('pending','active')", (uid,)).fetchone()[0] >= 5: return -1
        return db.execute("INSERT INTO market(seller,title,source,region,price,descr,secret,imgs,created,game,level) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                          (uid, title, source, region, price, descr, sec_enc(secret), json.dumps(imgs), time.time(), game, level)).lastrowid
def mk_get(mid): return q("SELECT * FROM market WHERE id=?", (mid,)).fetchone()
def mk_set(mid, frm, to, uid=None):
    """holatni o'zgartiradi (faqat frm holatidan). uid berilsa — faqat shu sotuvchi."""
    sql = "UPDATE market SET status=? WHERE id=? AND status IN (%s)" % ",".join("?" * len(frm))
    args = [to, mid, *frm]
    if uid is not None: sql += " AND seller=?"; args.append(uid)
    return q(sql, args).rowcount
def mk_active(): return q("SELECT * FROM market WHERE status='active' ORDER BY id DESC LIMIT 200").fetchall()
def mk_mine(uid):
    return (q("SELECT * FROM market WHERE seller=? ORDER BY id DESC LIMIT 50", (uid,)).fetchall(),
            q("SELECT * FROM market WHERE buyer=? ORDER BY sold_at DESC LIMIT 50", (uid,)).fetchall())
def mk_buy(mid, uid, fee):
    """('ok', e'lon, sotuvchiga tushgan summa) | ('gone'|'own'|'money', ...). Hammasi bitta tranzaksiyada: pul ikki marta yechilmaydi."""
    with _l:
        _begin()
        m = db.execute("SELECT * FROM market WHERE id=? AND status='active'", (mid,)).fetchone()
        if not m: db.execute("ROLLBACK"); return "gone", None, 0
        if m["seller"] == uid: db.execute("ROLLBACK"); return "own", None, 0
        if not db.execute("UPDATE users SET balance=balance-? WHERE id=? AND balance>=?", (m["price"], uid, m["price"])).rowcount:
            db.execute("ROLLBACK"); return "money", m, 0
        get = round(m["price"] * (100 - fee) / 100, 2)
        db.execute("UPDATE users SET balance=balance+? WHERE id=?", (get, m["seller"]))
        db.execute("UPDATE market SET status='sold', buyer=?, sold_at=? WHERE id=?", (uid, time.time(), mid))
        db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (uid, "Account purchase", -m["price"]))
        db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (m["seller"], "Account sale", get))
        db.execute("COMMIT"); return "ok", m, get

# ---------- AGENT 1: DC daftari (faqat o'qish; pul o'tkazish huquqi yo'q, hech qanday kalit saqlanmaydi) ----------
def ledger_parse(text):
    """DC bildirishnomasi: 'Зачисление средств / Summa 4.00 TJS / Data 19:17 13.12.26 / Otpravitel 992.. / Kod 214.. / Balans ..'
    Faqat 'Zachislenie' (kirim) bildirishnomalari 'in' hisoblanadi; 'Balans' va 'Komis' summalari hisobga olinmaydi."""
    import re
    low = text.lower(); g = lambda p: (re.search(p, text, re.I) or [None, None])[1]
    out = bool(re.search(r"успешно зачислено|сервис\s*:|на сумму|счет\s*:", low))   # siz xizmatga to'lagan (chiqim)
    inc = not out and bool(re.search(r"зачисление\s+средств|zachislenie", low))
    am = g(r"summa\s+(\d{1,7}[.,]\d{2})")
    cents = int(round(float(am.replace(",", ".")) * 100)) if am else None
    tx = None
    d = re.search(r"data\s+(\d{1,2}):(\d{2})\s+(\d{1,2})\.(\d{1,2})\.(\d{2})", text, re.I)
    if d:
        import config as C
        from datetime import datetime, timezone, timedelta
        try:
            hh, mi, dd, mo, yy = map(int, d.groups())
            tx = datetime(2000 + yy, mo, dd, hh, mi, tzinfo=timezone(timedelta(hours=C.TZ_HOURS))).timestamp()
        except Exception: tx = None
    return {"in": inc, "out": out, "cents": cents, "code": g(r"kod\s+(\S+)"), "sender": g(r"otpravitel\s+(\S+)"), "tx_ts": tx}
def ledger_add(text):
    """Bildirishnomani daftarga yozadi. Dublikat (shu 'Kod' yoki 120 soniyada bir xil matn) bo'lsa None. Aks holda yozuv qaytadi."""
    import hashlib
    now = time.time(); h = hashlib.sha1(text.encode()).hexdigest(); p = ledger_parse(text)
    with _l:
        if p["code"] and db.execute("SELECT 1 FROM dc_ledger WHERE code=?", (p["code"],)).fetchone(): return None
        if db.execute("SELECT 1 FROM dc_ledger WHERE h=? AND ts>?", (h, now - 120)).fetchone(): return None
        i = db.execute("INSERT INTO dc_ledger(ts,text,h,ucents,direction,code,sender,tx_ts) VALUES(?,?,?,?,?,?,?,?)",
                       (now, text[:1000], h, p["cents"], "in" if p["in"] else ("out" if p["out"] else "other"), p["code"], p["sender"], p["tx_ts"])).lastrowid
        return db.execute("SELECT * FROM dc_ledger WHERE id=?", (i,)).fetchone()
def ledger_find(cents, t_from, t_to):
    """Savol: 'shu summa, shu vaqt oralig'ida pul TUSHDIMI?' Faqat hali ishlatilmagan kirimlar. Faqat o'qiydi."""
    return q("SELECT * FROM dc_ledger WHERE direction='in' AND claimed_by IS NULL AND ucents=? AND COALESCE(tx_ts, ts) BETWEEN ? AND ? ORDER BY ts DESC", (cents, t_from, t_to)).fetchall()
def ledger_claim(lid, who):
    """Kirimni bitta to'lovga biriktiradi: bitta pul ikki mijozga/ikki chekka yozilmasin."""
    return q("UPDATE dc_ledger SET claimed_by=? WHERE id=? AND claimed_by IS NULL", (who, lid)).rowcount
def ledger_release(lid, who):
    """Biriktirish bekor (to'lov rad etilsa kirim yana bo'sh bo'ladi)."""
    return q("UPDATE dc_ledger SET claimed_by=NULL WHERE id=? AND claimed_by=?", (lid, who)).rowcount
