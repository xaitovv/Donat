import os, json
from dotenv import load_dotenv
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
AUTH_SECRET = os.getenv("AUTH_SECRET", "").strip()   # email kodi va akkaunt ma'lumotlarini shifrlash uchun (BOT_TOKEN dan alohida; bir marta qo'ying, o'zgartirmang)
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
MINIAPP_URL = os.getenv("MINIAPP_URL", "")
ORIGIN = os.getenv("ALLOWED_ORIGIN", "*")
PORT = int(os.getenv("PORT", "8080"))
CARD = os.getenv("CARD_NUMBER", "")
HOLDER = os.getenv("CARD_HOLDER", "")
SUPPORT = os.getenv("SUPPORT_USERNAME", "")
REF_PERCENT = 2  # referal bonus, %
CATALOG = json.load(open(os.path.join(os.path.dirname(__file__), "catalog.json"), encoding="utf-8"))
def find_item(game_id, item_id):
    for g in CATALOG["games"]:
        if g["id"] == game_id:
            for items in g["tabs"].values():
                for i in items:
                    if i["id"] == item_id:
                        return g, i
    return None, None

RATE = float(os.getenv("RUB_RATE", "0.108"))  # 1 RUB = RATE somoni
PAY = []
# Dushanbe City (DC) - telefon raqami bilan, Render'da: DCITY_PHONE, DCITY_HOLDER
DCITY_PHONE = os.getenv("DCITY_PHONE", os.getenv("DCITY_CARD", "")).strip()   # eski DCITY_CARD ham ishlayveradi
DCITY_HOLDER = os.getenv("DCITY_HOLDER", HOLDER)
if DCITY_PHONE:
    PAY.append({"id": "dc", "name": "Dushanbe City", "type": "phone", "value": DCITY_PHONE, "holder": DCITY_HOLDER, "cur": "TJS", "color": "#0b5fd1", "icon": "DC"})

def _url(v):
    v = v.strip()
    return "https://t.me/" + v[1:] if v.startswith("@") else v
CHANNEL_URL = _url(os.getenv("CHANNEL_URL", ""))   # yangiliklar kanali (https://t.me/... yoki @kanal)
LESSONS_URL = _url(os.getenv("LESSONS_URL", ""))   # darslar havolasi

TZ_HOURS = float(os.getenv("TZ_HOURS", "5"))  # admin xabarlaridagi vaqt (UTC+5)

# --- O'yinchi ID ni tekshirish (yetkazib beruvchi API'si, ixtiyoriy) ---
# IDCHECK_URL misol: https://api.provider.com/check?game={game}&uid={id}&region={region}&key=SIZNING_KALIT
IDCHECK_URL = os.getenv("IDCHECK_URL", "").strip()
def _jenv(name):
    try: return json.loads(os.getenv(name, "") or "{}")
    except Exception: return {}
IDCHECK_GAMES = _jenv("IDCHECK_GAMES")      # {"freefire":"ff","pubg":"pubgm"} (bizning o'yin id -> ularning kodi)
IDCHECK_HEADERS = _jenv("IDCHECK_HEADERS")  # {"Authorization":"Bearer ..."} kerak bo'lsa
IDCHECK_NICK = os.getenv("IDCHECK_NICK", "nickname")  # javobdagi nik joyi, masalan data.nickname

# --- Donatix (avto yetkazib berish) ---
DONATIX_KEY = os.getenv("DONATIX_KEY", "").strip()          # faqat Render Environment'da!
DONATIX_URL = os.getenv("DONATIX_URL", "https://donatix.tj/api/v1").rstrip("/")
USD_TJS = float(os.getenv("USD_TJS", "0") or 0)             # 1 USD = ? somoni (tannarx tekshiruvi uchun, ixtiyoriy)
DX_MIN_BALANCE = float(os.getenv("DX_MIN_BALANCE", "5") or 5)  # Donatix balansi shundan kam bo'lsa ogohlantiradi (USD)
ICON_BASE = (os.getenv("ICON_BASE", "").strip() or DONATIX_URL.split("/api")[0])   # Donatix rasm havolalari nisbiy bo'lsa, shu manzilga qo'shiladi (avval bu o'zgaruvchi yo'q edi: /dxicons va /dximport xato berardi)
ICON_TPL = os.getenv("ICON_TPL", "").strip()                # ixtiyoriy shablon: https://.../{cat}.png (Donatix rasm bermasa)
DX_CATEGORIES = {"freefire": "free_fire", "pubg": "pubg_mobile", "mlbb": "mobile_legends", **_jenv("DX_CATEGORIES")}
DX_QUERIES = {"freefire": "ff", "pubg": "pubg", "mlbb": "mobile legends", **_jenv("DX_QUERIES")}   # Donatix qidiruv so'zi (o'yin id -> matn)

DX_MARKUP = float(os.getenv("DX_MARKUP", "27") or 27) / 100.0   # Donatix narxiga ustama, % (standart 27)
_DXG = [
 {"id": "freefire", "name": "FREE FIRE", "sub": "Diamonds & Pass", "icon": "🔥", "color": "#1d4ed8", "kind": "topup", "cat": "free_fire", "q": "ff"},
 {"id": "pubg", "name": "PUBG MOBILE", "sub": "UC", "icon": "🪖", "color": "#3b6ea5", "kind": "topup", "cat": "pubg_mobile", "q": "pubg mobile"},
 {"id": "mlbb", "name": "MOBILE LEGENDS", "sub": "Diamonds", "icon": "⚔️", "color": "#7c3aed", "kind": "topup", "cat": "mobile_legends", "q": "mobile legends"},
 {"id": "coc", "name": "CLASH OF CLANS", "sub": "Gems", "icon": "🏰", "color": "#b45309", "kind": "topup", "cat": "clash_of_clans", "q": "clash of clans"},
 {"id": "fcmobile", "name": "EA SPORTS FC MOBILE", "sub": "FC Points", "icon": "⚽", "color": "#0f766e", "kind": "topup", "cat": "eafc_mobile", "q": "eafc mobile"},
 {"id": "tgpremium", "name": "TELEGRAM PREMIUM", "sub": "3 · 6 · 12", "icon": "💎", "color": "#2563eb", "kind": "telegram_premium"},
 {"id": "tgstars", "name": "TELEGRAM STARS", "sub": "Stars", "icon": "⭐", "color": "#f59e0b", "kind": "telegram_stars"},
]
try: DX_GAMES = json.loads(os.getenv("DX_GAMES", "") or "null") or _DXG
except Exception: DX_GAMES = _DXG

# --- Chekni AI bilan tekshirish (ixtiyoriy) ---
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
AI_MODEL = os.getenv("AI_MODEL", "claude-haiku-5-5").strip()
AI_URL = os.getenv("AI_URL", "https://api.anthropic.com/v1/messages").strip()
GEMINI_KEY = os.getenv("GEMINI_KEY", "").strip()   # bepul Gemini kaliti; qo'yilsa AI shu orqali ishlaydi (Claude kaliti o'rniga)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest").strip()

# --- Bajarilgan buyurtmalar kanali ---
ORDERS_CHANNEL = os.getenv("ORDERS_CHANNEL", "").strip()     # @kanal_nomi yoki -100... (bot kanalda admin bo'lishi kerak)
CH_FULL = os.getenv("CH_FULL", "0").strip() == "1"           # 1 = ID va Telegram ID to'liq ko'rsatiladi (standart: qisman yashiriladi)
CH_LANG = os.getenv("CH_LANG", "tg").strip()                 # kanal posti tili: tg, ru, uz, en

# --- Majburiy obuna ---
# REQUIRED_CHANNELS = @kanal1,@kanal2   yoki yopiq kanal uchun:  -1001234567890|https://t.me/+AbCdEf|Kanal nomi
# (vergul bilan ajrating; bot har bir kanalda ADMIN bo'lishi shart)
def _channels():
    out = []
    for p in os.getenv("REQUIRED_CHANNELS", "").replace("\n", ",").split(","):
        p = p.strip()
        if not p: continue
        cid, url, title = (p.split("|") + ["", ""])[:3]
        cid, url, title = cid.strip(), url.strip(), title.strip()
        if cid.startswith("https://t.me/") and "+" not in cid: cid = "@" + cid.rstrip("/").split("/")[-1]
        if not url and cid.startswith("@"): url = "https://t.me/" + cid[1:]
        try: chat = int(cid)
        except ValueError: chat = cid
        out.append({"id": chat, "url": url, "name": title or (cid if cid.startswith("@") else f"Kanal {len(out) + 1}")})
    return out
REQ_CHANNELS = _channels()

# «Buyurtmalar» tugmasi ochadigan kanal: ORDERS_URL bo'lmasa ORDERS_CHANNEL (@kanal) dan olinadi
ORDERS_URL = _url(os.getenv("ORDERS_URL", "")) or (_url(ORDERS_CHANNEL) if ORDERS_CHANNEL.startswith("@") else "")

# ---------- Do'stlar aksiyasi: N ta do'st taklif qilsa — bepul mahsulot ----------
REWARD_ON = os.getenv("REWARD_ON", "1") != "0"                      # 0 qilsangiz aksiya o'chadi
REWARD_NEED = int(os.getenv("REWARD_NEED", "10") or 10)             # nechta do'st kerak
REWARD_GAME = os.getenv("REWARD_GAME", "freefire")                  # bepul beriladigan o'yin (catalog id)
REWARD_ITEM = os.getenv("REWARD_ITEM", "ff0")                       # bepul mahsulot (110 💎) — katalog.json dagi id
REWARD_MATCH = os.getenv("REWARD_MATCH", "110").strip()             # Donatix katalogida id o'zgargan bo'lsa, mahsulot nomidagi shu son bo'yicha topiladi
REWARD_REGION = os.getenv("REWARD_REGION", "CIS").strip().upper()   # bir nechta region bo'lsa, shu region tanlanadi (topilmasa — eng arzoni)
REWARD_REPEAT = os.getenv("REWARD_REPEAT", "1") != "0"              # 1: har 10 ta do'st = 1 sovg'a; 0: faqat bir marta
REWARD_NEED_PAID = os.getenv("REWARD_NEED_PAID", "1") != "0"        # 1: faqat kamida bir marta to'lov qilgan do'stlar hisoblanadi (soxta akkauntlardan himoya)
INIT_MAX_AGE = int(os.getenv("INIT_MAX_AGE", "3600") or 3600)        # Telegram initData necha soniya amal qiladi (standart 1 soat; Mini App 1 soatdan ortiq ochiq tursa sessiya tugaydi)
PROXY_HOPS = max(1, int(os.getenv("PROXY_HOPS", "1") or 1))          # serveringiz oldidagi proksilar soni (Render: 1). IP X-Forwarded-For ning OXIRIDAN olinadi (soxtalashtirib bo'lmaydi)
TOP_MASK = os.getenv("TOP_MASK", "1") != "0"                         # 1: "Eng yaxshilar" ro'yxatida ism yashiriladi (Al***). 0: to'liq ism


# ================= KO'P MIJOZLI REJIM =================
# Quyidagi sozlamalar har bir mijozda (tenant) o'zgacha. ID=0 (platforma egasi) uchun avvalgidek Render env'dan olinadi.
# Eski kod `C.ADMIN_ID`, `C.PAY`... deb yozaveradi: qiymat joriy mijoz kontekstiga qarab qaytadi (PEP 562).
import tenant as _T
_TKEYS = ("BOT_TOKEN", "ADMIN_ID", "MINIAPP_URL", "CARD", "HOLDER", "SUPPORT", "PAY", "DCITY_PHONE", "DCITY_HOLDER",
          "CHANNEL_URL", "LESSONS_URL", "ORDERS_CHANNEL", "ORDERS_URL", "REQ_CHANNELS")
_BASE = {k: globals().pop(k) for k in _TKEYS}

def _t_pay(t):
    v = t.cfg("pay_value").strip()
    if not v: return []
    typ = t.cfg("pay_type") or ("card" if len("".join(c for c in v if c.isdigit())) >= 16 else "phone")
    return [{"id": "dc", "name": t.cfg("pay_name") or "Dushanbe City", "type": typ, "value": v, "holder": t.cfg("pay_holder"),
             "cur": "TJS", "color": "#0b5fd1", "icon": "DC"}]
def _t_miniapp(t):
    u = (_BASE["MINIAPP_URL"] or "").strip()
    if not u: return ""
    if "?" not in u and u.count("/") < 3: u += "/"
    return u + ("&" if "?" in u else "?") + f"tn={t.id}"
_TV = {
    "BOT_TOKEN": lambda t: t.token, "ADMIN_ID": lambda t: t.owner_uid, "MINIAPP_URL": _t_miniapp,
    "CARD": lambda t: t.cfg("pay_value"), "HOLDER": lambda t: t.cfg("pay_holder"), "SUPPORT": lambda t: t.cfg("support"),
    "PAY": _t_pay, "DCITY_PHONE": lambda t: t.cfg("pay_value"), "DCITY_HOLDER": lambda t: t.cfg("pay_holder"),
    "CHANNEL_URL": lambda t: _url(t.cfg("channel_url")), "LESSONS_URL": lambda t: _url(t.cfg("lessons_url")),
    "ORDERS_CHANNEL": lambda t: t.cfg("orders_channel"), "ORDERS_URL": lambda t: _url(t.cfg("orders_channel")) if t.cfg("orders_channel").startswith("@") else "",
    "REQ_CHANNELS": lambda t: [],   # majburiy obuna mijozlarda yo'q (keyingi bosqichda sozlanadigan qilinadi)
}
def __getattr__(name):
    if name in _TV:
        t = _T.CUR.get()
        return _TV[name](t) if (t is not None and t.id != 0) else _BASE[name]
    raise AttributeError(name)

# --- DC avto-to'ldirish (MacroDroid -> /dc-webhook) ---
DC_ADMIN_PHONE = os.getenv("DC_ADMIN_PHONE", "").strip()          # havoladagi a= (DC hisob raqami, masalan 9762000283775962)
DC_F1 = os.getenv("DC_F1", "133").strip()                         # havoladagi f1= (DC maydon kodi)
DC_WEBHOOK_SECRET = os.getenv("DC_WEBHOOK_SECRET", "").strip()    # MacroDroid x-secret sarlavhasi
DC_AUTO = bool(DC_ADMIN_PHONE and DC_WEBHOOK_SECRET)

# --- Balans to'ldirish chegaralari (bitta joyda; Render'da TOPUP_MIN / TOPUP_MAX bilan ham o'zgartirsa bo'ladi) ---
TOPUP_MIN = float(os.getenv("TOPUP_MIN", "5") or 5)
TOPUP_MAX = float(os.getenv("TOPUP_MAX", "5000") or 5000)   # chegara KIRITILGAN (asosiy) summaga tegishli; DC'da to'lanadigan noyob summa +0.01..0.09 ko'proq bo'ladi

# --- Akkaunt bozori ---
MARKET_FEE = float(os.getenv("MARKET_FEE", "10") or 10)      # bot komissiyasi, %
MARKET_MIN = float(os.getenv("MARKET_MIN", "5") or 5)
MARKET_MAX = float(os.getenv("MARKET_MAX", "5000") or 5000)

# --- Agent 2: chek -> DC daftaridan tekshirib avto-to'ldirish ---
AUTO_RECEIPT = os.getenv("AUTO_RECEIPT", "1") != "0"                 # 0 qilsangiz o'chadi (hammasi qo'lda)
AUTO_RECEIPT_MAX = float(os.getenv("AUTO_RECEIPT_MAX", "300") or 300)  # shundan katta summalar doim qo'lda

OFFICE_CHAT_ID = int(os.getenv("OFFICE_CHAT_ID", "0") or 0)   # "Ofis" guruhi: agentlar shu yerga yozib boradi (0 = o'chiq)

# --- Almaz TJ API (FreeFire, PUBG, Telegram Stars/Premium) — Donatix bilan birga ishlaydi ---
ALMAZ_KEY = os.getenv("ALMAZ_KEY", "").strip()                      # faqat Render Environment'da!
ALMAZ_URL = os.getenv("ALMAZ_URL", "http://222.167.220.118:8080/api/v1").rstrip("/")
AZ_MIN_BALANCE = float(os.getenv("AZ_MIN_BALANCE", "30") or 30)     # Almaz balansi (TJS) shundan kam bo'lsa ogohlantiradi

# Yangi yil aksiyasi: shu vaqtgacha ustama PROMO_MARKUP%, bannerda PROMO_PCT% yoziladi (Dushanbe vaqti, UTC+5)
PROMO_END = os.getenv("PROMO_END", "2026-12-31T23:59:59+05:00").strip()   # ISO sana; bo'sh yoki o'tgan sana = aksiya o'chiq
PROMO_PCT = int(os.getenv("PROMO_PCT", "50") or 50)                          # bannerda ko'rsatiladigan foiz
PROMO_MARKUP = float(os.getenv("PROMO_MARKUP", "1.0") or 1.0)               # aksiya vaqtidagi haqiqiy ustama, %
