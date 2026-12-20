"""Veb-sayt uchun kirish: Telegram (Login Widget) va email (bir martalik kod).

Telegram Mini App bilan ishlash o'zgarmaydi (initData). Brauzerdan kirganlar HttpOnly cookie sessiyasi bilan ishlaydi.

Akkaunt identifikatorlari:
  - Telegram orqali kirgan  -> haqiqiy Telegram ID (Mini App'dagi akkaunt bilan BIR XIL, balans ham umumiy)
  - Email orqali            -> WEB_BASE dan boshlanadigan alohida ID (Telegram ID'lar bilan to'qnashmaydi)
Email va Telegram hisoblari avtomatik birlashtirilmaydi.

Email kodi yuborish (bittasi yetarli):
  1) Brevo HTTPS API:  BREVO_API_KEY + MAIL_FROM (Brevo'da tasdiqlangan jo'natuvchi)   <- Render bepul tarifida ham ishlaydi
  2) SMTP:             SMTP_HOST, SMTP_PORT (465 yoki 587), SMTP_USER, SMTP_PASS (+ MAIL_FROM)
"""
import os, re, time, json, hmac, hashlib, secrets, asyncio, smtplib, ssl, logging, html as _html, urllib.request, urllib.error
from email.message import EmailMessage
from aiohttp import web
import config as C, database as D

WEB_BASE = 5_000_000_000_000_000          # Telegram ID'lar (~2^52 gacha) bilan kesishmaydi, JS uchun ham xavfsiz (< 2^53)
SESSION_DAYS = max(1, int(os.getenv("WEB_SESSION_DAYS", "30")))
ADMIN_SESSION_HOURS = 12                  # admin sessiyasi qisqa
LANGS = ("uz", "tg", "ru", "en")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,190}\.[A-Za-z]{2,24}$")

BREVO_KEY = os.getenv("BREVO_API_KEY", "").strip()
SMTP_HOST = os.getenv("SMTP_HOST", "").strip(); SMTP_PORT = int(os.getenv("SMTP_PORT", "465") or 465)
SMTP_USER = os.getenv("SMTP_USER", "").strip(); SMTP_PASS = os.getenv("SMTP_PASS", "")
MAIL_FROM = (os.getenv("MAIL_FROM", "") or SMTP_USER).strip()
MAIL_NAME = os.getenv("MAIL_FROM_NAME", "Donat").strip() or "Donat"
CODE_TTL = 600        # kod 10 daqiqa amal qiladi
RESEND_GAP = 45       # qayta yuborish oralig'i, soniya
MAX_TRIES = 5         # bitta kodga urinishlar; undan keyin 15 daqiqa blok
LOCK_SEC = 900

def mail_ready():
    return bool(MAIL_FROM and (BREVO_KEY or (SMTP_HOST and SMTP_USER and SMTP_PASS)))

def _schema(db):
    db.executescript("""
CREATE TABLE IF NOT EXISTS webident(provider TEXT, subject TEXT, uid INTEGER NOT NULL, email TEXT DEFAULT '', pw TEXT DEFAULT '', ts REAL, PRIMARY KEY(provider, subject));
CREATE INDEX IF NOT EXISTS ix_webident_uid ON webident(uid);
CREATE TABLE IF NOT EXISTS websess(h TEXT PRIMARY KEY, uid INTEGER NOT NULL, prov TEXT, exp REAL);
CREATE INDEX IF NOT EXISTS ix_websess_uid ON websess(uid);
CREATE TABLE IF NOT EXISTS emailcode(email TEXT PRIMARY KEY, h TEXT, exp REAL, tries INTEGER DEFAULT 0, ts REAL);
""")
D.add_init(_schema)   # har bir mijoz bazasida yaratiladi

def is_web(uid):
    """Telegram'da chat ID'si yo'q (email) foydalanuvchi: unga bot orqali xabar yuborib bo'lmaydi."""
    return isinstance(uid, int) and uid >= WEB_BASE

def email_of(uid):
    r = D.q("SELECT email FROM webident WHERE uid=? AND email<>'' LIMIT 1", (uid,)).fetchone()
    return r["email"] if r else ""

# ---------- akkaunt yaratish ----------
def _clean_name(n, fallback="User"):
    n = re.sub(r"\s+", " ", str(n or "")).strip()[:60]
    return n or fallback

def create_identity(provider, subject, name, email="", pw="", lang="ru"):
    """(uid, created). Foydalanuvchi va identifikator BIR tranzaksiyada yaratiladi."""
    lang = lang if lang in LANGS else "ru"
    with D._l:
        row = D.db.execute("SELECT uid FROM webident WHERE provider=? AND subject=?", (provider, subject)).fetchone()
        if row: return row["uid"], False
        D._begin()
        try:
            m = D.db.execute("SELECT MAX(id) m FROM users WHERE id>=?", (WEB_BASE,)).fetchone()["m"]
            uid = WEB_BASE if m is None else m + 1
            D.db.execute("INSERT INTO users(id,name,lang,ref,joined) VALUES(?,?,?,?,datetime('now'))",
                         (uid, _clean_name(name), lang, secrets.token_urlsafe(6).upper()))
            D.db.execute("INSERT INTO webident(provider,subject,uid,email,pw,ts) VALUES(?,?,?,?,?,?)",
                         (provider, subject, uid, email, pw, time.time()))
            D.db.execute("COMMIT")
            return uid, True
        except Exception:
            D.db.execute("ROLLBACK"); raise

# ---------- sessiyalar ----------
def _h(tok): return hashlib.sha256(tok.encode()).hexdigest()

def make_session(uid, prov):
    tok = secrets.token_urlsafe(32)
    ttl = ADMIN_SESSION_HOURS * 3600 if uid == C.ADMIN_ID else SESSION_DAYS * 86400
    now = time.time()
    D.q("INSERT INTO websess(h,uid,prov,exp) VALUES(?,?,?,?)", (_h(tok), uid, prov, now + ttl))
    D.q("DELETE FROM websess WHERE exp<?", (now,))
    D.q("DELETE FROM websess WHERE uid=? AND h NOT IN (SELECT h FROM websess WHERE uid=? ORDER BY exp DESC LIMIT 10)", (uid, uid))
    return tok, ttl

def session_user(tok):
    """Cookie bo'yicha foydalanuvchi (check_init bilan bir xil ko'rinishdagi dict) yoki None."""
    if not tok or not isinstance(tok, str) or len(tok) > 200: return None
    s = D.q("SELECT uid FROM websess WHERE h=? AND exp>?", (_h(tok), time.time())).fetchone()
    if not s: return None
    u = D.q("SELECT id,name,username FROM users WHERE id=?", (s["uid"],)).fetchone()
    if not u: return None
    return {"id": u["id"], "first_name": u["name"] or "", "last_name": "(sayt)" if is_web(u["id"]) else "", "username": u["username"] or "", "web": True}

def drop_session(tok):
    if tok: D.q("DELETE FROM websess WHERE h=?", (_h(tok),))

# ---------- Telegram ----------
def verify_telegram(data):
    """Telegram Login Widget imzosi: HMAC-SHA256(sha256(BOT_TOKEN)). Muddati 1 kun."""
    if not isinstance(data, dict) or not C.BOT_TOKEN: return None
    h = data.get("hash")
    if not isinstance(h, str) or len(data) > 12: return None
    check = "\n".join(sorted("%s=%s" % (k, v) for k, v in data.items() if k != "hash" and v is not None))
    calc = hmac.new(hashlib.sha256(C.BOT_TOKEN.encode()).digest(), check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc.encode(), h.encode()): return None   # bytes: ASCII bo'lmagan hash TypeError (500) bermasin
    try:
        if time.time() - int(data.get("auth_date", 0)) > 86400: return None
        int(data["id"])
    except Exception:
        return None
    return data

# ---------- email kodi ----------
def _code_h(email, code):
    return hmac.new((C.AUTH_SECRET or C.BOT_TOKEN or "k").encode(), ("%s:%s" % (email, code)).encode(), hashlib.sha256).hexdigest()

def issue_code(email):
    """(kod, sabab). sabab: None | 'wait' (juda tez) | 'locked' (ko'p xato urinish)."""
    now = time.time()
    row = D.q("SELECT ts,tries FROM emailcode WHERE email=?", (email,)).fetchone()
    if row and row["tries"] >= MAX_TRIES and now - row["ts"] < LOCK_SEC: return None, "locked"
    if row and now - row["ts"] < RESEND_GAP: return None, "wait"
    code = "%06d" % secrets.randbelow(10 ** 6)
    D.q("INSERT OR REPLACE INTO emailcode(email,h,exp,tries,ts) VALUES(?,?,?,0,?)", (email, _code_h(email, code), now + CODE_TTL, now))
    D.q("DELETE FROM emailcode WHERE exp<?", (now - 3600,))
    return code, None

def check_code(email, code):
    now = time.time()
    with D._l:   # urinishlar hisobi atomik
        row = D.db.execute("SELECT h,exp,tries FROM emailcode WHERE email=?", (email,)).fetchone()
        if not row or row["exp"] < now or row["tries"] >= MAX_TRIES: return False
        D.db.execute("UPDATE emailcode SET tries=tries+1, ts=? WHERE email=?", (now, email))
        ok = hmac.compare_digest(row["h"], _code_h(email, code))
        if ok: D.db.execute("DELETE FROM emailcode WHERE email=?", (email,))
        return ok

_MAILT = {
 "uz": ("Kirish kodi", "Sizning kirish kodingiz", "Kod 10 daqiqa amal qiladi. Agar kodni siz so'ramagan bo'lsangiz, bu xatni e'tiborsiz qoldiring."),
 "tg": ("Коди вуруд", "Коди вуруди шумо", "Код 10 дақиқа амал мекунад. Агар шумо код напурсида бошед, ин номаро нодида гиред."),
 "ru": ("Код входа", "Ваш код для входа", "Код действует 10 минут. Если вы не запрашивали код, просто проигнорируйте это письмо."),
 "en": ("Sign-in code", "Your sign-in code", "The code is valid for 10 minutes. If you didn't request it, just ignore this email."),
}

def send_mail(to, subject, text, html):
    """True/False. Brevo HTTPS API (Render bepul tarifida ham ishlaydi) yoki SMTP."""
    try:
        if BREVO_KEY:
            body = json.dumps({"sender": {"name": MAIL_NAME, "email": MAIL_FROM}, "to": [{"email": to}], "subject": subject,
                               "htmlContent": html, "textContent": text}).encode()
            rq = urllib.request.Request("https://api.brevo.com/v3/smtp/email", data=body, method="POST",
                                        headers={"api-key": BREVO_KEY, "Content-Type": "application/json", "accept": "application/json"})
            with urllib.request.urlopen(rq, timeout=12) as r: return 200 <= r.status < 300
        msg = EmailMessage(); msg["Subject"] = subject; msg["From"] = "%s <%s>" % (MAIL_NAME, MAIL_FROM); msg["To"] = to
        msg.set_content(text); msg.add_alternative(html, subtype="html")
        ctx = ssl.create_default_context()
        if SMTP_PORT == 465:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=12, context=ctx) as s: s.login(SMTP_USER, SMTP_PASS); s.send_message(msg)
        else:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=12) as s: s.starttls(context=ctx); s.login(SMTP_USER, SMTP_PASS); s.send_message(msg)
        return True
    except urllib.error.HTTPError as e:   # Brevo javobidagi sabab (masalan "Key not found") logda ko'rinsin; kod va kalit yozilmaydi
        try: body = e.read().decode("utf-8", "replace")[:300]
        except Exception: body = ""
        logging.warning("email yuborilmadi: HTTP %s %s", e.code, body)
        return False
    except Exception as e:
        logging.warning("email yuborilmadi: %s", type(e).__name__)   # kod va kalitlar logga tushmasin
        return False

def send_code(email, code, lang):
    t = _MAILT.get(lang) or _MAILT["ru"]
    subject = "%s — %s" % (code, t[0])
    text = "%s: %s\n\n%s\n" % (t[1], code, t[2])
    html = ('<div style="font-family:Arial,sans-serif;max-width:420px;margin:auto;padding:28px;border-radius:18px;background:#0f0f1a;color:#fff">'
            '<div style="font-size:20px;font-weight:700;margin-bottom:6px">%s</div><div style="color:#9aa0b8;font-size:14px">%s</div>'
            '<div style="font-size:36px;font-weight:800;letter-spacing:10px;margin:22px 0;padding:16px;text-align:center;border-radius:14px;background:#1c1b33;color:#a99bff">%s</div>'
            '<div style="color:#8a8fa8;font-size:12px;line-height:1.5">%s</div></div>') % (_html.escape(MAIL_NAME), _html.escape(t[1]), code, _html.escape(t[2]))
    return send_mail(email, subject, text, html)

# ---------- HTTP ----------
_deps = {}
auth_ip = {}; auth_em = {}; auth_snd = {}

def init(rl, client_ip, bot):
    _deps.update(rl=rl, ip=client_ip, bot=bot)

def _err(code, status=400): return web.json_response({"error": code}, status=status)

def _cookie(req, resp, tok, ttl):
    secure = req.scheme == "https" or req.headers.get("X-Forwarded-Proto", "") == "https"
    resp.set_cookie("sid", tok, max_age=ttl, httponly=True, secure=secure, samesite="Lax", path="/")
    return resp

async def _pre(req):
    """Umumiy tekshiruv: CSRF sarlavhasi (cross-site so'rov maxsus sarlavha qo'sha olmaydi), IP limiti, JSON."""
    if req.headers.get("X-Web") != "1": return None, _err("csrf", 403)
    if _deps["rl"](auth_ip, _deps["ip"](req), 30): return None, _err("rate", 429)
    try: b = await req.json()
    except Exception: return None, _err("bad")
    return (b, None) if isinstance(b, dict) else (None, _err("bad"))

def _done(req, uid, prov):
    tok, ttl = make_session(uid, prov)
    return _cookie(req, web.json_response({"ok": True}), tok, ttl)

def _email(b): return str(b.get("email") or "").strip().lower()
def _lang(b): return b.get("lang") if b.get("lang") in LANGS else "ru"

async def cfg(req):
    if _deps["rl"](auth_ip, _deps["ip"](req), 60): return _err("rate", 429)
    try: tg = (await _deps["bot"].me()).username
    except Exception: tg = ""
    return web.json_response({"tg": tg, "tg_id": C.BOT_TOKEN.split(":")[0], "email": mail_ready()})

async def a_telegram(req):
    b, e = await _pre(req)
    if e: return e
    d = verify_telegram(b.get("user"))
    if not d: return _err("telegram", 401)
    uid = int(d["id"])
    name = _clean_name(((d.get("first_name") or "") + " " + (d.get("last_name") or "")).strip(), "Telegram")
    D.user(uid, name)
    return _done(req, uid, "telegram")

async def a_email_send(req):
    b, e = await _pre(req)
    if e: return e
    email = _email(b)
    if not EMAIL_RE.match(email): return _err("email")
    if not mail_ready(): return _err("mail", 503)
    if _deps["rl"](auth_snd, _deps["ip"](req), 5) or _deps["rl"](auth_em, email, 3): return _err("rate", 429)
    code, why = issue_code(email)
    if why == "locked": return _err("rate", 429)
    if why == "wait": return web.json_response({"ok": True, "wait": RESEND_GAP})   # oldingi kod hali amalda
    if not await asyncio.to_thread(send_code, email, code, _lang(b)):
        D.q("DELETE FROM emailcode WHERE email=?", (email,))
        return _err("mail", 502)
    return web.json_response({"ok": True, "wait": RESEND_GAP})

async def a_email_verify(req):
    b, e = await _pre(req)
    if e: return e
    email = _email(b); code = str(b.get("code") or "").strip()
    if not EMAIL_RE.match(email) or not re.fullmatch(r"\d{6}", code): return _err("code", 401)
    if _deps["rl"](auth_em, email + "|v", 10): return _err("rate", 429)
    if not check_code(email, code): return _err("code", 401)
    uid, _ = create_identity("email", email, email.split("@")[0], email, "", _lang(b))
    return _done(req, uid, "email")

async def a_logout(req):
    if req.headers.get("X-Web") != "1": return _err("csrf", 403)
    drop_session(req.cookies.get("sid"))
    resp = web.json_response({"ok": True}); resp.del_cookie("sid", path="/")
    return resp

def routes():
    return [web.get("/api/auth/config", cfg), web.post("/api/auth/telegram", a_telegram),
            web.post("/api/auth/email/send", a_email_send), web.post("/api/auth/email/verify", a_email_verify),
            web.post("/api/auth/logout", a_logout)]
