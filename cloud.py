"""Barcha bazalarni (data.db, master.db, tenants/t<ID>.db) Google Drive yoki Supabase Storage'ga zaxiralaydi va yo'qolgan bo'lsa tiklaydi.
Google Drive: GDRIVE_URL, GDRIVE_KEY (gdrive.gs ga qarang). Ikkalasi bo'lsa Drive ishlatiladi.
Supabase: SUPABASE_URL, SUPABASE_KEY (secret / service_role kalit), SUPABASE_BUCKET (standart: backup, PRIVATE bo'lsin)."""
import base64, gzip, json, logging, os, sqlite3, tempfile, time, urllib.request, urllib.error

URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
KEY = os.getenv("SUPABASE_KEY", "").strip()
BUCKET = os.getenv("SUPABASE_BUCKET", "backup").strip()
REFRESH = 12 * 3600          # o'zgarish bo'lmasa ham shu oraliqda qayta yuklanadi
_state = {}                  # nom -> (total_changes, vaqt)

GURL = os.getenv("GDRIVE_URL", "").strip()
GKEY = os.getenv("GDRIVE_KEY", "").strip()

def enabled(): return bool((GURL and GKEY) or (URL and KEY))

def _drive(name, data=None):
    body = {"key": GKEY, "name": name, "op": "get" if data is None else "put"}
    if data is not None: body["data"] = base64.b64encode(data).decode()
    rq = urllib.request.Request(GURL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(rq, timeout=60) as r: j = json.loads(r.read().decode())   # JSON bo'lmasa (login sahifasi) xato beradi
    if not j.get("ok"): raise RuntimeError(f"drive: {j.get('error')}")
    if data is not None: return b""
    if j.get("found") is False: raise FileNotFoundError(name)
    return base64.b64decode(j["data"])

def _req(name, data=None):
    if GURL and GKEY: return _drive(name, data)
    h = {"apikey": KEY, "Authorization": f"Bearer {KEY}"}
    if data is not None: h.update({"x-upsert": "true", "Content-Type": "application/gzip"})
    rq = urllib.request.Request(f"{URL}/storage/v1/object/{BUCKET}/{name}", data=data, headers=h, method="GET" if data is None else "POST")
    with urllib.request.urlopen(rq, timeout=60) as r: return r.read()

def restore(path):
    """Fayl yo'q bo'lsa bulutdan tiklaydi. Bulutga ulanib bo'lmasa XATO beradi:
    bo'sh baza bilan ishga tushib, yaxshi zaxirani ustidan yozib yubormaslik uchun."""
    if not enabled() or (os.path.exists(path) and os.path.getsize(path) > 0): return
    name = os.path.basename(path) + ".gz"
    for n in range(3):
        try:
            data = gzip.decompress(_req(name)); break
        except FileNotFoundError:
            return logging.warning("cloud: %s hali yo'q", name)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if "Object not found" in body: return logging.warning("cloud: %s hali yo'q", name)
            err = f"HTTP {e.code} {body[:200]}"
        except Exception as e:
            err = repr(e)
        if n == 2: raise RuntimeError(f"cloud: {name} tiklanmadi: {err}")
        time.sleep(3)
    tmp = path + ".restore"
    with open(tmp, "wb") as f: f.write(data)
    c = sqlite3.connect(tmp)
    try: ok = c.execute("PRAGMA quick_check").fetchone()[0] == "ok"
    finally: c.close()
    if not ok: raise RuntimeError(f"cloud: {name} buzilgan")
    os.replace(tmp, path)
    logging.warning("cloud: %s tiklandi (%d KB)", name, len(data) // 1024)

def push(name, conn, lock, force=False):
    """Baza o'zgargan bo'lsa nusxasini yuklaydi."""
    if not enabled(): return
    old = _state.get(name); ch = conn.total_changes
    if old and not force and ch == old[0] and time.time() - old[1] < REFRESH: return
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "s.db")
        with lock:
            ch = conn.total_changes
            dst = sqlite3.connect(p)
            try: conn.backup(dst)
            finally: dst.close()
        with open(p, "rb") as f: data = gzip.compress(f.read())
    try: _req(name + ".gz", data)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"cloud: {name} yuklanmadi: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:200]}") from None
    _state[name] = (ch, time.time())
