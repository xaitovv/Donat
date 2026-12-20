"""Ta'minotchilar: Donatix (https://donatix.tj/api/v1) va Almaz TJ API. Kalitlar faqat Render Environment'da.
Almaz TJ: Free Fire, PUBG Mobile, Telegram Stars/Premium. Qolgan o'yinlar Donatix'da qoladi.
Almaz mahsulot/buyurtma kodlari 'az:' bilan boshlanadi — shu orqali so'rov kerakli ta'minotchiga boradi."""
import asyncio, json, logging, re, time, urllib.request, urllib.error, urllib.parse
import os
import config as C

# config.py eski bo'lsa ham ishlaydi: qiymatlar to'g'ridan-to'g'ri Render Environment'dan o'qiladi
ALMAZ_KEY = getattr(C, "ALMAZ_KEY", os.getenv("ALMAZ_KEY", "").strip())
ALMAZ_URL = getattr(C, "ALMAZ_URL", os.getenv("ALMAZ_URL", "http://222.167.220.118:8080/api/v1").rstrip("/"))

if ALMAZ_KEY and ALMAZ_URL.startswith("http://"):
    logging.warning("ALMAZ_URL shifrlanmagan (http://): API kalit va buyurtmalar ochiq tarmoqda ketadi. Ta'minotchidan https manzil so'rang yoki ALMAZ_URL ni https:// ga o'zgartiring.")
_CACHE = {}; LAST = {}
RATE = [lambda: C.USD_TJS]            # main.py o'rnatadi: 1 USD = ? TJS (Almaz narxlarini ichki USD ga o'tkazish uchun)
def enabled(): return bool(C.DONATIX_KEY or ALMAZ_KEY)
def az_enabled(): return bool(ALMAZ_KEY)

def _req(method, path, body, headers, base, key):
    h = {"X-API-Key": key, "Accept": "application/json", "User-Agent": "Mozilla/5.0 (compatible; DiavexBot/1.0)", **headers}
    data = None
    if body is not None:
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    req = urllib.request.Request(base + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return r.status, r.read(400_000)
    except urllib.error.HTTPError as e:
        return e.code, e.read(400_000)

async def _call(base, key, tag, method, path, body=None, headers=None):
    """(http_status, json yoki None). 0 = tarmoq xatosi / timeout (natija noaniq)."""
    if not key: return 0, None
    try: st, raw = await asyncio.to_thread(_req, method, path, body, headers or {}, base, key)
    except Exception as e:
        logging.warning("%s network error: %s", tag, e); return 0, None
    try: data = json.loads(raw.decode("utf-8", "replace"))
    except Exception: data = None
    if st not in (200, 201) or (isinstance(data, dict) and data.get("ok") is False):
        LAST["err"] = (method, tag + path.split("?")[0], st, err_code(data), str((data or {}).get("error") or "")[:160] if isinstance(data, dict) else raw[:120].decode("utf-8", "replace"))
    return st, data
async def call(method, path, body=None, headers=None):      # Donatix
    return await _call(C.DONATIX_URL, C.DONATIX_KEY, "donatix", method, path, body, headers)
async def acall(method, path, body=None, headers=None):     # Almaz TJ
    return await _call(ALMAZ_URL, ALMAZ_KEY, "almaz", method, path, body, headers)

def err_code(d):
    return str((d or {}).get("code") or "") if isinstance(d, dict) else ""

# ---------------- Almaz TJ ----------------
# (kalit, ko'rinadigan nom, eski kategoriya [config.py dagi o'yin uchun], Almaz 'other_games' ichidan topish so'zlari, shu o'yinda Donatix'dan olib tashlanadigan so'zlar, config.py dagi o'yin id)
_G = [
 ("freefire", "FREE FIRE", "free_fire", [], ["freefire"], "freefire"),
 ("ffcis", "FREE FIRE ЛАЙК (СНГ)", None, [], [], None),
 ("pubg", "PUBG MOBILE", "pubg_mobile", [], ["pubgmobile"], "pubg"),
 ("fcmobile", "EA SPORTS FC MOBILE", "eafc_mobile", ["fcmobile", "eafc"], ["eafcmobile", "fcmobile"], "fcmobile"),
 ("zenless", "ZENLESS ZONE ZERO", None, ["zenless", "zzz"], ["zenless"], None),
 ("arenabreakout", "ARENA BREAKOUT INFINITE", None, ["arenabreakout"], ["arenabreakout"], None),
 ("bigo", "BIGO LIVE", None, ["bigo"], ["bigo"], None),
 ("wuthering", "WUTHERING WAVES", None, ["wuthering", "wuwa"], ["wuthering"], None),
 ("stumble", "STUMBLE GUYS", None, ["stumble"], ["stumble"], None),
 ("steam", "STEAM", None, ["steam"], ["steam"], None),
 ("lords", "LORDS MOBILE", None, ["lordsmobile", "lords"], ["lordsmobile"], None),
 ("identityv", "IDENTITY V", None, ["identityv"], ["identityv"], None),
 ("honkai", "HONKAI: STAR RAIL", None, ["starrail", "honkai"], ["starrail", "honkai"], None),
 ("roblox", "ROBLOX", None, ["roblox", "robux"], ["roblox"], None),
]
_GK = {g[0]: g for g in _G}
_CATMAP = {"ff_cis": "freefire", "pubg": "pubg"}   # Almaz kategoriyasi -> o'yin (ff_id = Indonesiya, bizga kerak emas)
_PFX = [("ffcis_", "freefire"), ("levelpass_", "freefire"), ("likes_cis_", "ffcis"), ("pubg_", "pubg"),
        ("eafcid_", "fcmobile"), ("eafckh_", "fcmobile"), ("eafcmy_", "fcmobile"), ("eafcsg_", "fcmobile"),
        ("steam_", "steam"), ("bigo_", "bigo"), ("abi_", "arenabreakout"), ("roblox_", "roblox"), ("lm_", "lords"),
        ("wuwa_", "wuthering"), ("stumbleguys_", "stumble"), ("idv_", "identityv"), ("hsr_", "honkai"), ("zzz_", "zenless")]   # mahsulot kodi boshlanishi (Almaz botidagi haqiqiy kodlar)
_REG = {"eafcid_": ("ID", "Indonesia"), "eafckh_": ("KH", "Cambodia"), "eafcmy_": ("MY", "Malaysia"), "eafcsg_": ("SG", "Singapore")}   # FC Mobile regionlari
_nz = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower())
_PL = [0.0, None, []]   # vaqt, mahsulotlar, o'yinga ulanmaganlar
def _az_game(p):
    pid = str(p.get("id") or "").lower()
    for pre, k in _PFX:
        if pid.startswith(pre): return k
    k = _CATMAP.get(p.get("category"))
    if k: return k
    if p.get("category") != "other_games": return None
    hay = _nz(p.get("id"))   # faqat kod bo'yicha (nomdagi so'zlar adashtirmasin)
    return next((g[0] for g in _G if any(w in hay for w in g[3])), None)
def _az_norm(p):
    if not isinstance(p, dict) or not p.get("id"): return None
    gk = _az_game(p)
    if not gk: return None
    try: price = float(p.get("price"))
    except Exception: return None
    rate = 0.0
    try: rate = float(RATE[0]() or 0)
    except Exception as _e: logging.getLogger("donat").warning("e'tiborsiz xato: %r", _e)
    if price <= 0 or rate <= 0: return None   # kurs yozilmagan bo'lsa narxni hisoblab bo'lmaydi (main.py ham shuni so'raydi)
    g = _GK[gk]; title = str(p.get("title") or p["id"]).strip()
    mm = re.match(r"^([^\w]*)(.*)$", title, re.S); emo = (mm.group(1) or "").strip(); name = (mm.group(2) or title).strip() or title
    fl = p.get("fields") if isinstance(p.get("fields"), list) else []
    reg, rgt = next((v for pre, v in _REG.items() if str(p["id"]).lower().startswith(pre)), ("", ""))
    return {"product_id": "az:" + str(p["id"]), "gk": gk, "region": reg, "region_title": rgt, "name": name, "title": name, "emoji": emo, "category_id": g[2] or ("az_" + gk),
            "category_name": g[1], "price_usd": price / rate, "fields": fl, "kind": "topup", "supplier": "almaz"}
async def _az_all(fresh=False):
    """Almaz mahsulotlari (2 daqiqa keshlanadi: API 120 so'rov/daqiqa). Xato bo'lsa eski kesh."""
    if not ALMAZ_KEY: return []
    if not fresh and _PL[1] is not None and time.time() - _PL[0] < 120: return _PL[1]
    st, d = await acall("GET", "/products")
    items = d.get("items") if st == 200 and isinstance(d, dict) and d.get("ok") else None
    if items is None: return _PL[1] or []
    out = [n for n in (_az_norm(p) for p in items) if n]
    un = [(p.get("id"), p.get("title"), p.get("category_title"), p.get("group")) for p in items if isinstance(p, dict) and p.get("id") and not _az_game(p)]
    _PL[0], _PL[1], _PL[2] = time.time(), out, un
    return out
def az_covered(): return {p["gk"] for p in (_PL[1] or [])}
def az_static_ids(): return {_GK[k][5] for k in az_covered() if _GK[k][5]}
def az_drop_keys(): return [w for k in az_covered() for w in _GK[k][4]]
def az_unmatched(): return _PL[2]
def _az_f(fields):
    if not isinstance(fields, dict): fields = {"player_id": str(fields)}
    return {("username" if k == "telegram_username" else k): v for k, v in fields.items()}
def _az_ord(d):
    try:
        o = d.get("order")
        if isinstance(o, dict):
            if o.get("id") is not None: o["order_id"] = "az:" + str(o["id"])
            if o.get("reason"): o["error"] = str(o["reason"])
    except Exception as _e: logging.getLogger("donat").warning("e'tiborsiz xato: %r", _e)
    return d
async def az_balance():
    st, d = await acall("GET", "/balance")
    try: return float(d["balance"]) if st == 200 and d and d.get("ok") else None
    except Exception: return None

# ---------------- umumiy (marshrutlash) ----------------
async def balance():
    st, d = await call("GET", "/balance")
    try: return float(d["balance"]) if st == 200 and d and d.get("ok") else None
    except Exception: return None

async def categories():
    st, d = await call("GET", "/categories")
    out = list((d.get("items") or d.get("categories") or []) if st == 200 and d else [])
    have = {str(c.get("category_id") or c.get("id")) for c in out}
    for p in await _az_all():
        if p["category_id"] not in have:
            have.add(p["category_id"]); out.append({"category_id": p["category_id"], "name": p["category_name"] + " (Almaz TJ)"})
    return out

async def _dx_products(category, q, kind, limit, pages):
    out = []
    if not C.DONATIX_KEY: return out
    for p in range(pages):
        path = f"/products?kind={kind}&limit={limit}&offset={p * limit}"
        if category: path += f"&category_id={urllib.parse.quote(category)}"
        if q: path += f"&q={urllib.parse.quote(q)}"
        st, d = await call("GET", path)
        items = (d or {}).get("items") or []
        if st != 200 or not items: break
        out += items
        if len(items) < limit: break
    return out

async def products(category=None, q=None, kind="topup", limit=500, pages=4):
    az = await _az_all()
    dx = await _dx_products(category, q, kind, limit, pages)
    keys = az_drop_keys()
    if keys: dx = [p for p in dx if not any(k in _nz(str(p.get("category_id")) + " " + str(p.get("category_name"))) for k in keys)]   # Almaz bor o'yinlar Donatix'dan olinmaydi
    ws = [w for w in re.split(r"\s+", str(q or "").lower()) if w]; mine = []
    for p in az:
        if kind and p["kind"] != kind: continue
        if category and not _nz(p["category_id"]).startswith(_nz(category)): continue
        if ws:
            hay = " ".join(str(p.get(k) or "") for k in ("product_id", "name", "category_id", "category_name", "gk")).lower()
            if not all(w in hay for w in ws): continue
        mine.append(p)
    return mine + dx

async def product(pid, fresh=False):
    """Bitta mahsulot (keshlanadi). None = topilmadi/xato."""
    if str(pid).startswith("az:"):
        return next((p for p in await _az_all(fresh) if p["product_id"] == str(pid)), None)
    c = _CACHE.get(pid)
    if c and not fresh and time.time() - c[0] < 600: return c[1]
    st, d = await call("GET", f"/products/{urllib.parse.quote(pid)}")
    p = None
    if st == 200 and isinstance(d, dict) and d.get("ok"):
        p = d.get("product") or d.get("item") or ((d.get("items") or [None])[0])
    if p: _CACHE[pid] = (time.time(), p)
    return p

async def account_check(sku, fields):
    """('ok', nik) | ('noid', '') | ('unv', ''). fields: dict yoki oddiy player_id matni."""
    if str(sku).startswith("az:"):
        st, d = await acall("POST", "/check", {"product": sku[3:], **_az_f(fields)})
        if st == 200 and isinstance(d, dict) and d.get("ok"):
            if d.get("supported") is False: return "unv", ""
            if d.get("valid") is True: return "ok", str(d.get("nickname") or d.get("player_name") or d.get("name") or "")[:40]
            if d.get("valid") is False: return "noid", ""
        if st == 400 and err_code(d) == "invalid_field": return "noid", ""
        return "unv", ""
    if not isinstance(fields, dict): fields = {"player_id": str(fields)}
    st, d = await call("POST", "/accounts/check", {"product_id": sku, "fields": fields})
    if st == 200 and d and d.get("ok"):
        if d.get("supported") is False: return "unv", ""
        if d.get("valid") is True: return "ok", str(d.get("player_name") or "")[:40]
        if d.get("valid") is False: return "noid", ""
    if st == 400 and err_code(d) in ("player_not_found", "account_not_found"): return "noid", ""
    return "unv", ""

async def create_order(sku, fields, key, qty=None):
    if str(sku).startswith("az:"):
        if qty and int(qty) != 1:   # Almaz hujjatida miqdor yo'q: noto'g'ri miqdor yetkazilmasin, admin qo'lda bajaradi
            return 400, {"ok": False, "code": "qty_unsupported", "error": "miqdor Almaz API'da qo'llanmaydi (qo'lda bajaring)"}
        st, d = await acall("POST", "/orders", {"product": sku[3:], **_az_f(fields)}, {"Idempotency-Key": str(key)[:100]})
        if st == 400 and isinstance(d, dict) and d.get("code") == "invalid_field": d["code"] = "player_not_found"   # ID noto'g'ri formatda
        return st, _az_ord(d)
    if not isinstance(fields, dict): fields = {"player_id": str(fields)}
    body = {"product_id": sku, "fields": fields}
    if qty: body["quantity"] = qty
    return await call("POST", "/orders", body, {"Idempotency-Key": key})

async def order_status(dx_id):
    s = str(dx_id)
    if s.startswith("az:"):
        st, d = await acall("GET", f"/orders/{urllib.parse.quote(s[3:])}")
        return st, _az_ord(d)
    return await call("GET", f"/orders/{urllib.parse.quote(s)}")

def hint(st, code=""):
    if st == 0: return "Donatix'ga ulanib bo'lmadi (tarmoq xatosi yoki manzil noto'g'ri). DONATIX_URL ni tekshiring."
    if st == 401: return "Kalit noto'g'ri, to'liq emas yoki o'chirilgan. Donatix'da «Скопировать» bilan kalitni TO'LIQ nusxalab, Render'dagi DONATIX_KEY ni almashtiring."
    if st == 403: return "Kirish taqiqlangan (hisob/IP bloklangan yoki himoya tizimi)."
    if st == 429: return "So'rovlar ko'p yoki IP vaqtincha bloklangan. 15 daqiqa kuting."
    if st >= 500: return "Donatix serverida muammo, keyinroq urinib ko'ring."
    return "Javob kutilgan ko'rinishda emas."
def last_error_text():
    e = LAST.get("err")
    if not e: return ""
    m, p, st, code, msg = e
    return f"{m} {p} → HTTP {st} {code} {msg}".strip()
