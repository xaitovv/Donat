"""Platforma API: mijoz (kelajakdagi bot egasi) o'z botini ulaydi, sozlaydi va ulgurji balansini to'ldiradi.

Bu so'rovlar FAQAT platforma egasining Mini App'idan (ID=0) keladi. Mijozning o'z botida bu yo'llar yopiq.
Ulgurji balans mijozning platforma botidagi oddiy balansidan to'ldiriladi (mavjud to'lov/chek tizimi o'zgarmaydi).
"""
import json, logging, re, time, urllib.request
from aiohttp import web
import asyncio
import config as C, database as D, tenant as TN

MAX_BOTS = 3                      # bitta foydalanuvchi ulay oladigan botlar soni
MIN_FUND, MAX_FUND = 10, 20000    # bir marta o'tkaziladigan summa chegarasi (somoni)
TOKEN_RE = re.compile(r"^\d{6,12}:[A-Za-z0-9_-]{30,50}$")
_deps = {}
def init(rl, set_webhook, bot_of_owner):
    _deps.update(rl=rl, set_webhook=set_webhook, owner_bot=bot_of_owner)

def _forbid_tenant():
    return web.json_response({"error": "forbidden"}, status=403) if TN.current().id else None

def _view(t):
    return {"id": t.id, "bot": t.bot_username, "status": t.status, "wallet": round(TN.get(t.id).row["wallet"], 2),
            "cfg": {k: t.cfg(k) for k in TN.CFG_KEYS}, "url": f"https://t.me/{t.bot_username}" if t.bot_username else ""}

async def mine(r):
    if (x := _forbid_tenant()): return x
    return web.json_response({"ok": True, "bots": [_view(t) for t in TN.by_owner(r["u"]["id"])], "max": MAX_BOTS,
                              "my_balance": round(r["u"]["balance"], 2), "margin": float(TN.pcfg_get("tn_margin", "10") or 10)})

def _getme(token):
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/getMe", headers={"User-Agent": "donat-platform"})
    with urllib.request.urlopen(req, timeout=15) as resp: return json.loads(resp.read().decode())

async def connect(r):
    """Token → tekshiriladi → mijoz yaratiladi → webhook o'rnatiladi. Mijoz shu botda admin bo'ladi."""
    if (x := _forbid_tenant()): return x
    uid = r["u"]["id"]
    if _deps["rl"](_attempts, uid, 6): return web.json_response({"error": "rate"}, status=429)
    d = await r.json(); token = str(d.get("token") or "").strip()
    if not TOKEN_RE.match(token): return web.json_response({"error": "bad", "msg": "Token noto'g'ri ko'rinadi. BotFather bergan to'liq tokenni yuboring."})
    if len(TN.by_owner(uid)) >= MAX_BOTS: return web.json_response({"error": "limit", "max": MAX_BOTS})
    try: me = (await asyncio.to_thread(_getme, token)).get("result") or {}
    except Exception: return web.json_response({"error": "bad", "msg": "Token Telegram'da topilmadi yoki bekor qilingan."})
    if not me.get("id") or not me.get("is_bot"): return web.json_response({"error": "bad", "msg": "Bu bot tokeni emas."})
    owner_me = await _deps["owner_bot"]().me()
    if me["id"] == owner_me.id: return web.json_response({"error": "bad", "msg": "Bu platformaning o'z boti."})
    try: t = TN.create(uid, token, me["id"], me.get("username") or "")
    except RuntimeError as e:
        logging.error("connect: %s", e); return web.json_response({"error": "server"}, status=500)
    if t is None: return web.json_response({"error": "bad", "msg": "Bu bot allaqachon ulangan."})
    D.conn(t.id)   # baza yaratiladi
    ok = await _deps["set_webhook"](t)
    if not ok:
        TN.set_status(t.id, "deleted"); return web.json_response({"error": "server", "msg": "Webhook o'rnatilmadi. Keyinroq urinib ko'ring."}, status=500)
    return web.json_response({"ok": True, "bot": _view(t)})
_attempts = {}

def _own(r, d):
    t = TN.get(d.get("id")) if str(d.get("id") or "").isdigit() else None
    return t if t and t.owner_uid == r["u"]["id"] and t.status != "deleted" else None

def _clean_cfg(d):
    """Sozlamalarni tekshiradi. (kw, xato_matni)"""
    kw = {}
    for k in ("pay_value", "pay_holder", "support", "channel_url", "lessons_url", "shop_name"):
        if k in d:
            v = re.sub(r"[\x00-\x1f<>]", "", str(d[k] or "")).strip()[:100]
            if k == "pay_value" and v and not re.fullmatch(r"[\d +\-]{7,24}", v): return None, "Karta yoki telefon raqami noto'g'ri."
            kw[k] = v
    return kw, None

async def settings(r):
    """Platforma Mini App'idan: botning to'lov raqami va aloqa sozlamalari."""
    if (x := _forbid_tenant()): return x
    d = await r.json(); t = _own(r, d)
    if not t: return web.json_response({"error": "bad"})
    kw, err = _clean_cfg(d)
    if err: return web.json_response({"error": "bad", "msg": err})
    TN.set_cfg(t.id, **kw)
    return web.json_response({"ok": True, "bot": _view(TN.get(t.id))})

# ---- Mijozning O'Z botidagi admin paneli uchun (ID != 0, faqat shu botning egasi)
def _tn_admin(r):
    t = TN.current()
    return t if t.id and r["u"]["id"] == t.owner_uid else None
async def tn_get(r):
    t = _tn_admin(r)
    if not t: return web.json_response({"error": "forbidden"}, status=403)
    row = TN.get(t.id).row
    try: plat = (await _deps["owner_bot"]().me()).username or ""
    except Exception: plat = ""
    return web.json_response({"ok": True, "wallet": round(row["wallet"], 2), "cfg": {k: t.cfg(k) for k in TN.CFG_KEYS}, "plat_bot": plat,
                              "log": [{"amount": x["amount"], "kind": x["kind"], "ref": x["ref"], "ts": x["ts"]} for x in TN.wallet_log(t.id, 20)]})
async def tn_set(r):
    t = _tn_admin(r)
    if not t: return web.json_response({"error": "forbidden"}, status=403)
    kw, err = _clean_cfg(await r.json())
    if err: return web.json_response({"error": "bad", "msg": err})
    TN.set_cfg(t.id, **kw); return web.json_response({"ok": True})

async def fund(r):
    """Ulgurji balansni to'ldirish: mijozning platformadagi balansidan o'tkaziladi (atomik, ikki tomonlama yozuv)."""
    if (x := _forbid_tenant()): return x
    d = await r.json(); t = _own(r, d)
    try: a = round(float(d.get("amount")), 2)
    except Exception: a = 0
    if not t or not (MIN_FUND <= a <= MAX_FUND): return web.json_response({"error": "bad"})
    uid = r["u"]["id"]
    with D._l:
        ok = D.db.execute("UPDATE users SET balance=balance-? WHERE id=? AND balance>=?", (a, uid, a)).rowcount == 1
        if ok: D.db.execute("INSERT INTO fin(uid,title,amount) VALUES(?,?,?)", (uid, f"Wholesale wallet #{t.id}", -a))
    if not ok: return web.json_response({"error": "funds", "balance": round(D.user(uid)["balance"], 2)})   # qulfdan tashqarida (D.user ham qulf oladi)
    try: nb = TN.wallet_add(t.id, a, "fund", str(uid))
    except Exception:
        nb = None; logging.exception("fund: wallet_add")
    if nb is None:   # yozib bo'lmadi: pul qaytariladi
        with D._l: D.db.execute("UPDATE users SET balance=balance+? WHERE id=?", (a, uid))
        return web.json_response({"error": "server"}, status=500)
    return web.json_response({"ok": True, "wallet": round(nb, 2), "my_balance": round(D.user(uid)["balance"], 2)})

async def wallet_log(r):
    if (x := _forbid_tenant()): return x
    t = _own(r, {"id": r.query.get("id")})
    if not t: return web.json_response({"error": "bad"})
    return web.json_response({"ok": True, "log": [{"amount": x["amount"], "kind": x["kind"], "ref": x["ref"], "ts": x["ts"]} for x in TN.wallet_log(t.id, 50)]})

async def disconnect(r):
    if (x := _forbid_tenant()): return x
    d = await r.json(); t = _own(r, d)
    if not t: return web.json_response({"error": "bad"})
    if round(TN.get(t.id).row["wallet"], 2) > 0 and not d.get("confirm"): return web.json_response({"error": "wallet", "wallet": round(TN.get(t.id).row["wallet"], 2)})
    try: await t.bot.delete_webhook() if t.bot else None
    except Exception: logging.exception("disconnect: delete_webhook")
    TN.set_status(t.id, "paused"); return web.json_response({"ok": True})

def routes():
    return [web.get("/api/platform/mine", mine), web.post("/api/platform/connect", connect), web.post("/api/platform/settings", settings),
            web.post("/api/platform/fund", fund), web.get("/api/platform/wallet", wallet_log), web.post("/api/platform/disconnect", disconnect),
            web.get("/api/admin/tn", tn_get), web.post("/api/admin/tn", tn_set)]
