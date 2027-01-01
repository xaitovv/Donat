import html as H
import io
import json as _json, urllib.request, urllib.error, urllib.parse
import re, math, hashlib
import receipt_ai as AI
from datetime import datetime, timezone, timedelta
import logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(filename)s:%(lineno)d %(message)s")   # xato joyi (fayl:qator) logning o'zida avtomatik chiqadi
log = logging.getLogger("donat")
import asyncio, base64, gzip, hmac, json, time
from urllib.parse import parse_qsl
from aiohttp import web
from aiogram import Bot, Dispatcher, F, BaseMiddleware
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.types import (Update, Message, CallbackQuery, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
                           InlineKeyboardButton, WebAppInfo, BufferedInputFile, FSInputFile, InputMediaDocument, InputMediaPhoto)
from aiogram.types import BotCommand, BotCommandScopeAllPrivateChats, BotCommandScopeChat, BotCommandScopeChatMember
import config as C, database as D, donatix as DX, persist, gdrive as GD
import tenant as TN
import webauth as WA, platform_api as PL
try: from aiogram.exceptions import TelegramRetryAfter
except Exception:
    class TelegramRetryAfter(Exception): retry_after = 1



import os
HERE = os.path.dirname(os.path.abspath(__file__))
dp = Dispatcher()
def owner(fn):
    """Katalog (Donatix mahsulotlari, o'yinlar, kurs, ustama) har doim platforma egasining bazasidan o'qiladi: mijozlar uni ko'radi, o'zgartira olmaydi."""
    import functools
    @functools.wraps(fn)
    def w(*a, **k):
        with TN.use(TN.OWNER): return fn(*a, **k)
    return w
def bot_of(t=None):
    """Mijozning Bot obyekti (birinchi chaqiruvda yaratiladi)."""
    t = t or TN.current()
    if t.bot is None: t.bot = Bot(C.BOT_TOKEN if t.id == 0 else t.token)
    return t.bot
class _BotProxy:
    """`bot` — joriy mijozning botiga yo'naltiruvchi proksi: eski kod `bot.send_message(...)` deb yozaveradi."""
    def __getattr__(self, n): return getattr(bot_of(), n)
bot = _BotProxy()

# ---------- BOT ----------
PICK = "🌐 Tilni tanlang · Выберите язык · Забонро интихоб кунед · Choose language"
W = {
 "tg": dict(text="👋 <b>Хуш омадед ба Diavex Shop!</b>\n\n🎮 Донат барои бозиҳои дӯстдоштаатон: зуд, арзон ва бехатар.\n\n✨ Бо мо хеле қулай аст!\n\n🙏 Ташаккур, ки моро интихоб кардед!", shop="🛍 Оғози харид", les="🎬 Дарсҳо", ord="📝 Фармоишҳо", chan="📢 Канали хабарҳо", lang="🌐 Забон", sup="💬 Дастгирӣ"),
 "ru": dict(text="👋 <b>Добро пожаловать в Diavex Shop!</b>\n\n🎮 Донат для ваших любимых игр: быстро, выгодно и безопасно.\n\n✨ С нами удобно!\n\n🙏 Спасибо, что выбрали нас!", shop="🛍 Начать покупки", les="🎬 Уроки", ord="📝 Заказы", chan="📢 Канал новостей", lang="🌐 Язык", sup="💬 Поддержка"),
 "uz": dict(text="👋 <b>Diavex Shop'ga xush kelibsiz!</b>\n\n🎮 Sevimli o'yinlaringiz uchun donat: tez, arzon va xavfsiz.\n\n✨ Biz bilan juda qulay!\n\n🙏 Bizni tanlaganingiz uchun rahmat!", shop="🛍 Xaridni boshlash", les="🎬 Darslar", ord="📝 Buyurtmalar", chan="📢 Yangiliklar kanali", lang="🌐 Til", sup="💬 Yordam"),
 "en": dict(text="👋 <b>Welcome to Diavex Shop!</b>\n\n🎮 Top-ups for your favorite games: fast, affordable and safe.\n\n✨ It's easy with us!\n\n🙏 Thank you for choosing us!", shop="🛍 Start shopping", les="🎬 Tutorials", ord="📝 Orders", chan="📢 News channel", lang="🌐 Language", sup="💬 Support"),
}
FID = {}
def picker():
    b = lambda t, l: InlineKeyboardButton(text=t, callback_data="lg_" + l)
    return InlineKeyboardMarkup(inline_keyboard=[[b("🇺🇿 O'zbekcha", "uz"), b("🇹🇯 Тоҷикӣ", "tg")], [b("🇷🇺 Русский", "ru"), b("🇬🇧 English", "en")]])

def _kb(w):
    url = app_url("/"); ok = bool(url)
    rows = []
    if ok: rows.append([InlineKeyboardButton(text=w["shop"], web_app=WebAppInfo(url=url))])
    r = []
    if C.LESSONS_URL.startswith("http"): r.append(InlineKeyboardButton(text=w["les"], url=C.LESSONS_URL))
    if C.ORDERS_URL.startswith("http"): r.append(InlineKeyboardButton(text=w["ord"], url=C.ORDERS_URL))
    elif ok: r.append(InlineKeyboardButton(text=w["ord"], web_app=WebAppInfo(url=app_url("/?go=hist"))))
    if r: rows.append(r)
    if C.CHANNEL_URL.startswith("http"): rows.append([InlineKeyboardButton(text=w["chan"], url=C.CHANNEL_URL)])
    r = [InlineKeyboardButton(text=w["lang"], callback_data="chlang")]
    r.append(InlineKeyboardButton(text=w["sup"], callback_data="sup"))   # ichki yordam: admin profili ko'rsatilmaydi
    rows.append(r)
    return InlineKeyboardMarkup(inline_keyboard=rows)

async def welcome(chat_id, l):
    l = l if l in W else "ru"; w = W[l]; kb = _kb(w)
    try:
        msg = await bot.send_photo(chat_id, FID.get((TN.current().id, l)) or FSInputFile(os.path.join(HERE, f"welcome_{l}.jpg")), caption=w["text"], parse_mode="HTML", reply_markup=kb)
        FID[(TN.current().id, l)] = msg.photo[-1].file_id
    except Exception:
        logging.exception("welcome: photo failed")
        try:
            await bot.send_message(chat_id, w["text"], parse_mode="HTML", reply_markup=kb)
        except Exception:
            logging.exception("welcome: keyboard failed")
            await bot.send_message(chat_id, w["text"], parse_mode="HTML")


# ---------- MAJBURIY OBUNA ----------
_TS = {
 "uz": dict(t="🔒 <b>Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling</b>\n\nObuna bo'lgach «✅ Tekshirish» tugmasini bosing.", chk="✅ Tekshirish", no="❌ Siz hali hamma kanalga obuna bo'lmagansiz!"),
 "tg": dict(t="🔒 <b>Барои истифодаи бот ба каналҳои зерин обуна шавед</b>\n\nБаъд аз обуна тугмаи «✅ Тафтиш»-ро пахш кунед.", chk="✅ Тафтиш", no="❌ Шумо ҳанӯз ба ҳамаи каналҳо обуна нашудаед!"),
 "ru": dict(t="🔒 <b>Для использования бота подпишитесь на каналы ниже</b>\n\nПосле подписки нажмите «✅ Проверить».", chk="✅ Проверить", no="❌ Вы ещё не подписались на все каналы!"),
 "en": dict(t="🔒 <b>Please subscribe to the channels below to use the bot</b>\n\nThen tap “✅ Check”.", chk="✅ Check", no="❌ You haven't subscribed to all channels yet!"),
}
SUB_OK = {}; SUB_WARNED = set()
async def sub_missing(uid, fresh=False):
    """Obuna bo'lmagan kanallar ro'yxati (bo'sh = hammasi joyida). Admin va sozlanmagan holatda doim bo'sh."""
    if not C.REQ_CHANNELS or uid == C.ADMIN_ID: return []
    if not fresh and time.time() - SUB_OK.get(uid, 0) < 120: return []
    async def one(ch):
        try:
            mb = await bot.get_chat_member(ch["id"], uid)
            if mb.status in ("left", "kicked") or (mb.status == "restricted" and getattr(mb, "is_member", True) is False): return ch
        except Exception as e:   # bot kanalda admin emas / kanal topilmadi: foydalanuvchini qamamaymiz, adminga bir marta xabar beramiz
            logging.warning("sub check %s: %s", ch["id"], e)
            if ch["id"] not in SUB_WARNED:
                SUB_WARNED.add(ch["id"]); asyncio.create_task(admin_say(f"⚠️ Majburiy obuna: <code>{H.escape(str(ch['id']))}</code> kanalini tekshirib bo'lmadi. Bot shu kanalda ADMIN ekanini va REQUIRED_CHANNELS to'g'ri yozilganini tekshiring.\n<code>{H.escape(str(e))[:200]}</code>"))
        return None
    miss = [x for x in await asyncio.gather(*(one(ch) for ch in C.REQ_CHANNELS)) if x]
    if not miss:
        if len(SUB_OK) > 20000: SUB_OK.clear()
        SUB_OK[uid] = time.time()
    return miss
def sub_kb(l, miss):
    rows = [[InlineKeyboardButton(text="📢 " + ch["name"], url=ch["url"])] for ch in miss if ch["url"].startswith("http")]
    rows.append([InlineKeyboardButton(text=_TS[l]["chk"], callback_data="chksub")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
async def gate(chat_id, uid, l):
    """True = obuna bor, davom etish mumkin. Aks holda obuna xabarini yuboradi va False qaytaradi."""
    l = l if l in _TS else "ru"
    miss = await sub_missing(uid, fresh=True)
    if not miss: return True
    await bot.send_message(chat_id, _TS[l]["t"], parse_mode="HTML", reply_markup=sub_kb(l, miss))
    return False

@dp.callback_query(F.data == "chksub")
async def chksub(c: CallbackQuery):
    l = lang_of(c.from_user.id); l = l if l in _TS else "ru"
    miss = await sub_missing(c.from_user.id, fresh=True)
    if miss:
        await c.answer(_TS[l]["no"], show_alert=True)
        try: await c.message.edit_reply_markup(reply_markup=sub_kb(l, miss))
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
        return
    await c.answer()
    try: await c.message.delete()
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    if not has_phone(c.from_user.id): return await ask_phone(c.from_user.id, l)
    await welcome(c.from_user.id, l)


# ---------- AKKAUNTNI QULFLASH (faqat admin qo'yadi) ----------
_BLK = {
 "uz": "🚫 <b>Sizning akkauntingiz qulflangan.</b>\nBotdan foydalanish cheklangan. Xato bo'lgan bo'lsa, yordamga yozing.",
 "tg": "🚫 <b>Ҳисоби шумо қулф карда шудааст.</b>\nИстифодаи бот маҳдуд карда шудааст. Агар хато бошад, ба дастгирӣ нависед.",
 "ru": "🚫 <b>Ваш аккаунт заблокирован.</b>\nИспользование бота ограничено. Если это ошибка, напишите в поддержку.",
 "en": "🚫 <b>Your account has been locked.</b>\nAccess to the bot is restricted. If this is a mistake, contact support.",
}
_FRZ = {
 "uz": "🧊 <b>Hisobingiz vaqtincha muzlatildi.</b>\nSabab: {reason}\nMuddat: {until} gacha (taxminan {h} soat).\nXato bo'lgan bo'lsa, yordamga yozing.",
 "tg": "🧊 <b>Ҳисоби шумо муваққатан яхкарда шуд.</b>\nСабаб: {reason}\nМуддат: то {until} (тақрибан {h} соат).\nАгар хато бошад, ба дастгирӣ нависед.",
 "ru": "🧊 <b>Ваш аккаунт временно заморожен.</b>\nПричина: {reason}\nДо: {until} (примерно {h} ч.).\nЕсли это ошибка, напишите в поддержку.",
 "en": "🧊 <b>Your account is temporarily frozen.</b>\nReason: {reason}\nUntil: {until} (about {h} h).\nIf this is a mistake, contact support.",
}
def block_state(uid):
    """None (ochiq) | ("perm", 0, "") doimiy qulf | ("freeze", tugash_vaqti, sabab) vaqtinchalik muzlatish."""
    r = D.q("SELECT blocked, frozen_until, frozen_reason FROM users WHERE id=?", (uid,)).fetchone()
    if not r: return None
    if r["blocked"]: return ("perm", 0.0, "")
    fu = float(r["frozen_until"] or 0)
    if fu > time.time(): return ("freeze", fu, r["frozen_reason"] or "")
    return None
def fmt_until(ts): return datetime.fromtimestamp(ts, timezone(timedelta(hours=C.TZ_HOURS))).strftime("%d.%m.%Y %H:%M")
def blk_text(uid, plain=False):
    r = D.q("SELECT lang FROM users WHERE id=?", (uid,)).fetchone()
    l = r["lang"] if r and r["lang"] in _BLK else "ru"
    st = block_state(uid)
    if st and st[0] == "freeze":
        tm = re.sub(r"<[^>]+>", "", _FRZ[l]) if plain else _FRZ[l]
        return tm.format(reason=(st[2] or "—") if plain else H.escape(st[2] or "—"), until=fmt_until(st[1]), h=max(1, math.ceil((st[1] - time.time()) / 3600)))
    return re.sub(r"<[^>]+>", "", _BLK[l]) if plain else _BLK[l]
def is_blocked(uid):
    if uid == C.ADMIN_ID: return False
    return block_state(uid) is not None
class BlockMW(BaseMiddleware):
    """Har bir xabar/tugma oldidan: username'ni yangilaydi, qulflangan mijozni o'z tilida ogohlantirib to'xtatadi."""
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if u and not u.is_bot:
            try: D.q("UPDATE users SET username=? WHERE id=? AND COALESCE(username,'')!=?", (u.username or "", u.id, u.username or ""))
            except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
            if is_blocked(u.id):
                try:
                    if isinstance(event, CallbackQuery): await event.answer(blk_text(u.id, True), show_alert=True)
                    else: await event.answer(blk_text(u.id), parse_mode="HTML", reply_markup=ReplyKeyboardRemove())
                except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
                return
        return await handler(event, data)
dp.message.outer_middleware(BlockMW()); dp.callback_query.outer_middleware(BlockMW())

# ---------- MAJBURIY TELEFON RAQAM ----------
_PH = {
 "uz": dict(ask="📱 <b>Davom etish uchun telefon raqamingizni yuboring</b>\n\nPastdagi «📱 Nomerni yuborish» tugmasini bosing va Telegram so'ragan ruxsatni tasdiqlang.\n\n⚠️ Faqat o'zingizning Telegram raqamingiz qabul qilinadi. Raqamsiz xarid qilib va balansni to'ldirib bo'lmaydi.", btn="📱 Nomerni yuborish", other="❌ Bu sizning raqamingiz emas. Faqat o'zingizning Telegram raqamingizni yuboring: pastdagi tugmani bosing.", ok="✅ Raqamingiz qabul qilindi. Rahmat!"),
 "tg": dict(ask="📱 <b>Барои идома додан рақами телефони худро фиристед</b>\n\nТугмаи «📱 Фиристодани рақам»-ро пахш кунед ва иҷозати Telegram-ро тасдиқ намоед.\n\n⚠️ Танҳо рақами Telegram-и худи шумо қабул мешавад. Бе рақам харид кардан ва балансро пур кардан мумкин нест.", btn="📱 Фиристодани рақам", other="❌ Ин рақами шумо нест. Танҳо рақами Telegram-и худро фиристед: тугмаи поёнро пахш кунед.", ok="✅ Рақами шумо қабул шуд. Ташаккур!"),
 "ru": dict(ask="📱 <b>Для продолжения отправьте свой номер телефона</b>\n\nНажмите кнопку «📱 Отправить номер» ниже и подтвердите запрос разрешения Telegram.\n\n⚠️ Принимается только номер вашего Telegram-аккаунта. Без номера нельзя покупать и пополнять баланс.", btn="📱 Отправить номер", other="❌ Это не ваш номер. Отправьте только номер своего Telegram-аккаунта: нажмите кнопку ниже.", ok="✅ Ваш номер принят. Спасибо!"),
 "en": dict(ask="📱 <b>Please share your phone number to continue</b>\n\nTap the «📱 Share number» button below and confirm Telegram's permission prompt.\n\n⚠️ Only your own Telegram number is accepted. You can't buy or top up your balance without it.", btn="📱 Share number", other="❌ This is not your number. Please share only your own Telegram number: tap the button below.", ok="✅ Your number has been received. Thank you!"),
}
def has_phone(uid):
    if uid == C.ADMIN_ID: return True
    r = D.q("SELECT phone FROM users WHERE id=?", (uid,)).fetchone()
    return bool(r and (r["phone"] or "").strip())
def phone_kb(l):
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=_PH[l]["btn"], request_contact=True)]], resize_keyboard=True, is_persistent=True)
async def ask_phone(chat_id, l, key="ask"):
    l = l if l in _PH else "ru"
    await bot.send_message(chat_id, _PH[l][key], parse_mode="HTML", reply_markup=phone_kb(l))
async def proceed(chat_id, uid, l):
    """Til tanlangach: avval telefon raqam (majburiy), keyin obuna, keyin salomlashuv."""
    if not has_phone(uid): return await ask_phone(chat_id, l)
    if await gate(chat_id, uid, l): await welcome(chat_id, l)

@dp.message(F.contact)
async def got_contact(m: Message):
    uid = m.from_user.id; u = D.user(uid, m.from_user.full_name); l = u["lang"] if u["lang"] in _PH else "ru"
    ct = m.contact
    # faqat o'zining raqami: contact.user_id yuboruvchiniki bo'lishi shart (boshqaning kontakti yoki forward qilingani o'tmaydi)
    if ct.user_id != uid or m.forward_origin:
        return await ask_phone(m.chat.id, l, "other")
    ph = "+" + re.sub(r"\D", "", ct.phone_number or "")
    if len(ph) < 8: return await ask_phone(m.chat.id, l, "other")
    D.q("UPDATE users SET phone=? WHERE id=?", (ph, uid))
    await m.answer(_PH[l]["ok"], reply_markup=ReplyKeyboardRemove())
    if await gate(m.chat.id, uid, l): await welcome(m.chat.id, l)

async def check_sus_ref(inv):
    """Bir taklif qiluvchiga 1 soat ichida 5+ yangi akkaunt kirsa — soxta 'do'stlar' bo'lishi mumkin."""
    try:
        n = D.q("SELECT COUNT(*) c FROM users WHERE invited_by=? AND joined > datetime('now','-1 hour')", (inv,)).fetchone()["c"]
        if n >= 5 and not D.q("SELECT 1 FROM alerts WHERE uid=? AND kind='ref' AND ts > datetime('now','-1 hour')", (inv,)).fetchone():
            r = f"1 soat ichida {n} ta yangi akkaunt uning taklif havolasi orqali kirdi (soxta 'do'stlar' bo'lishi mumkin)"
            D.alert_add(inv, "ref", r); await notify_alert(inv, r)
    except Exception: logging.exception("check_sus_ref")
@dp.message(CommandStart())
async def start(m: Message, command: CommandObject):
    u = D.user(m.from_user.id, m.from_user.full_name, command.args)
    if command.args and u["invited_by"]: await check_sus_ref(u["invited_by"])
    if not u["lang_set"]: return await m.answer(PICK, reply_markup=picker())
    await proceed(m.chat.id, m.from_user.id, u["lang"])

@dp.message(Command("lang"))
async def lang_cmd(m: Message):
    D.user(m.from_user.id, m.from_user.full_name)
    await m.answer(PICK, reply_markup=picker())

@dp.callback_query(F.data == "chlang")
async def chlang(c: CallbackQuery):
    await c.message.answer(PICK, reply_markup=picker()); await c.answer()

@dp.callback_query(F.data.regexp(r"^lg_(uz|tg|ru|en)$"))
async def pick_lang(c: CallbackQuery):
    l = c.data[3:]
    D.user(c.from_user.id, c.from_user.full_name)
    D.q("UPDATE users SET lang=?, lang_set=1 WHERE id=?", (l, c.from_user.id))
    await c.answer()
    try: await c.message.delete()
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    await proceed(c.from_user.id, c.from_user.id, l)

def _frz_rows(tid):
    """Chek xabari tagidagi qo'shimcha qator: muzlatish / balansni 0 qilish (faqat admin ko'radi)."""
    t = D.q("SELECT uid FROM topups WHERE id=?", (tid,)).fetchone()
    on = bool(t and block_state(t["uid"]) and block_state(t["uid"])[0] == "freeze")
    return [[InlineKeyboardButton(text="🔓 Muzlatishni olish" if on else "🧊 24 soat muzlatish", callback_data=f"fu{tid}" if on else f"fz{tid}"),
             InlineKeyboardButton(text="💥 Balansni 0 qilish", callback_data=f"zb{tid}")]]
def rcpt_kb(tid, warn=False):
    first = ([InlineKeyboardButton(text="⚠️ Shubhali — tasdiqlash", callback_data=f"okw{tid}"), InlineKeyboardButton(text="❌ Rad etish", callback_data=f"no{tid}")] if warn
             else [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"ok{tid}"), InlineKeyboardButton(text="❌ Rad etish", callback_data=f"no{tid}")])
    return InlineKeyboardMarkup(inline_keyboard=[first] + _frz_rows(tid))
def _is_warn(c):
    try: return any((b.callback_data or "").startswith("okw") for row in c.message.reply_markup.inline_keyboard for b in row)
    except Exception: return False
async def _frz_done(c, tid, note):
    kb = rcpt_kb(tid, _is_warn(c))
    try: await c.message.edit_caption(caption=(c.message.html_text or "") + "\n\n" + note, parse_mode="HTML", reply_markup=kb)
    except Exception:
        try: await c.message.edit_reply_markup(reply_markup=kb)
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
@dp.callback_query(F.data.regexp(r"^(fz|fu|zb|zc|fx)\d+$|^fr\d+:[1-4]$"))
async def frz_cb(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    act = c.data[:2]; tid = int(re.match(r"\d+", c.data[2:]).group())
    t = D.q("SELECT uid FROM topups WHERE id=?", (tid,)).fetchone()
    if not t: return await c.answer("To'lov topilmadi", show_alert=True)
    uid = t["uid"]
    if uid == C.ADMIN_ID: return await c.answer("Adminga qo'llab bo'lmaydi", show_alert=True)
    if act == "fx":
        try: await c.message.edit_reply_markup(reply_markup=rcpt_kb(tid, _is_warn(c)))
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
        return await c.answer()
    if act == "fz":   # sabab tanlash
        rows = [[InlineKeyboardButton(text=v, callback_data=f"fr{tid}:{k}")] for k, v in FRZ_REASONS.items()] + [[InlineKeyboardButton(text="◀ Bekor", callback_data=f"fx{tid}")]]
        try: await c.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
        return await c.answer("Sababni tanlang — 24 soatga muzlatiladi")
    if act == "fr":
        reason = FRZ_REASONS[c.data.split(":")[1]]
        until = await do_freeze(uid, 24, reason)
        await c.answer("🧊 Muzlatildi", show_alert=True)
        return await _frz_done(c, tid, f"🧊 <b>Mijoz 24 soatga muzlatildi</b> ({H.escape(reason)}) — {fmt_until(until)} gacha")
    if act == "fu":
        do_unfreeze(uid); await c.answer("🔓 Muzlatish olib tashlandi", show_alert=True)
        return await _frz_done(c, tid, "🔓 Muzlatish olib tashlandi")
    if act == "zb":   # tasdiq so'raladi
        bal = float(D.q("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()["balance"] or 0)
        rows = [[InlineKeyboardButton(text=f"💥 Ha, {bal:.2f} c. ni 0 qilish", callback_data=f"zc{tid}")], [InlineKeyboardButton(text="◀ Bekor", callback_data=f"fx{tid}")]]
        try: await c.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
        return await c.answer(f"Mijoz balansi: {bal:.2f} c. Rostdan 0 qilasizmi?", show_alert=True)
    if act == "zc":
        old = do_zero(uid, "chek tekshiruvida (vzlom/firibgarlik)")
        await c.answer(f"💥 Balans 0 qilindi (avval {old:.2f} c.)", show_alert=True)
        return await _frz_done(c, tid, f"💥 <b>Mijoz balansi 0 qilindi</b> (avval {old:.2f} c.)")
@dp.message(F.photo)  # mijoz chek yuboradi -> adminga
async def receipt(m: Message):
    t = D.q("SELECT id FROM topups WHERE uid=? AND status='pending' ORDER BY id DESC", (m.from_user.id,)).fetchone()
    if not t or not has_phone(m.from_user.id): return await m.answer("—")
    fu = "tg:" + m.photo[-1].file_unique_id
    if D.rhash_get(fu) or D.q("SELECT 1 FROM rhash WHERE tid=?", (t["id"],)).fetchone():   # bu chek ishlatilgan yoki bu so'rovga chek allaqachon yuborilgan
        return await m.answer("⚠️ Chek allaqachon yuborilgan / Чек уже отправлен")
    D.rhash_add(fu, t["id"])
    await m.copy_to(C.ADMIN_ID, caption=f"Top up #{t['id']} от {m.from_user.id}", reply_markup=rcpt_kb(t["id"]))
    await m.answer("✅ Chek qabul qilindi / Чек получен")

@dp.callback_query(F.data.regexp(r"^(ok|no)\d+$"))
async def decide(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    tid = int(c.data[2:]); okay = c.data.startswith("ok"); done = False
    if okay:
        t = D.approve_topup(tid, C.REF_PERCENT)
        if t: done = True; await tell(t["uid"], "okd", amt=f"{t['amount']:.2f}", no=tid)
    else:
        t = D.q("SELECT * FROM topups WHERE id=? AND status='pending'", (tid,)).fetchone()
        if t and D.q("UPDATE topups SET status='rejected' WHERE id=? AND status='pending'", (tid,)).rowcount:
            done = True; await tell(t["uid"], "rej", no=tid)
    try:
        if done and not c.message.photo and c.message.text: await c.message.edit_text(c.message.html_text + ("\n\n✅ <b>Tasdiqlandi</b>" if okay else "\n\n❌ <b>Rad etildi</b>"), parse_mode="HTML")
        elif done: await c.message.edit_caption(caption=(c.message.html_text or "").replace("\n\n🤖 AI tekshirmoqda...", "") + ("\n\n✅ <b>Tasdiqlandi</b>" if okay else "\n\n❌ <b>Rad etildi</b>"), parse_mode="HTML")
        else: await c.message.edit_reply_markup()
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    await c.answer("OK" if done else "—")

CUR = {"ru": "TJS", "uz": "TJS", "tg": "TJS", "en": "TJS"}
LINE = "━━━━━━━━━━━━━━━━━━"
T = {
 "tg": dict(
  acc="✅ <b>Фармоиши шумо қабул шуд!</b>\n\n📦 Маҳсулот: <b>{item}</b>\n🆔 ID: {pid}\n🏷 Фармоиш: #{oid}\n\n⏳ Иҷро мешавад, лутфан интизор шавед.\nТайёр шуд, хабар мефиристем! 🎮",
  done="🎉 <b>Фармоиши шумо иҷро шуд!</b>\n" + LINE + "\n🎮 Бозӣ: <b>{game}</b>\n📦 Маҳсулот: <b>{item}</b>\n🆔 ID бозингар: {pid}{nick}\n💰 Пардохт шуд: <b>{price} {cur}</b>\n🏷 Фармоиш: <b>#{oid}</b>\n" + LINE + "\n\nТашаккур барои харид! 🙏\n\n⭐ <b>Хизматро баҳо диҳед:</b>",
  nick="\n🎭 Никнейм: <b>{v}</b>", thx="Ташаккур барои баҳо! {s}"),
 "ru": dict(
  acc="✅ <b>Ваш заказ принят!</b>\n\n📦 Товар: <b>{item}</b>\n🆔 ID: {pid}\n🏷 Заказ: #{oid}\n\n⏳ Выполняется, пожалуйста, подождите.\nКак только будет готово — сообщим! 🎮",
  done="🎉 <b>Ваш заказ выполнен!</b>\n" + LINE + "\n🎮 Игра: <b>{game}</b>\n📦 Товар: <b>{item}</b>\n🆔 ID игрока: {pid}{nick}\n💰 Оплачено: <b>{price} {cur}</b>\n🏷 Заказ: <b>#{oid}</b>\n" + LINE + "\n\nСпасибо за покупку! 🙏\n\n⭐ <b>Оцените сервис:</b>",
  nick="\n🎭 Никнейм: <b>{v}</b>", thx="Спасибо за оценку! {s}"),
 "uz": dict(
  acc="✅ <b>Buyurtmangiz qabul qilindi!</b>\n\n📦 Mahsulot: <b>{item}</b>\n🆔 ID: {pid}\n🏷 Buyurtma: #{oid}\n\n⏳ Bajarilmoqda, iltimos kuting.\nTayyor bo'lgach, xabar beramiz! 🎮",
  done="🎉 <b>Buyurtmangiz bajarildi!</b>\n" + LINE + "\n🎮 O'yin: <b>{game}</b>\n📦 Mahsulot: <b>{item}</b>\n🆔 O'yinchi ID: {pid}{nick}\n💰 To'landi: <b>{price} {cur}</b>\n🏷 Buyurtma: <b>#{oid}</b>\n" + LINE + "\n\nXaridingiz uchun rahmat! 🙏\n\n⭐ <b>Xizmatni baholang:</b>",
  nick="\n🎭 Nikneym: <b>{v}</b>", thx="Bahoyingiz uchun rahmat! {s}"),
 "en": dict(
  acc="✅ <b>Your order has been accepted!</b>\n\n📦 Product: <b>{item}</b>\n🆔 ID: {pid}\n🏷 Order: #{oid}\n\n⏳ In progress, please wait.\nWe will notify you when it is ready! 🎮",
  done="🎉 <b>Your order is complete!</b>\n" + LINE + "\n🎮 Game: <b>{game}</b>\n📦 Product: <b>{item}</b>\n🆔 Player ID: {pid}{nick}\n💰 Paid: <b>{price} {cur}</b>\n🏷 Order: <b>#{oid}</b>\n" + LINE + "\n\nThank you for your purchase! 🙏\n\n⭐ <b>Rate our service:</b>",
  nick="\n🎭 Nickname: <b>{v}</b>", thx="Thanks for rating! {s}"),
}
_T2 = {
 "tg": dict(wr="💬 Шарҳ навиштан", ask="💬 <b>Шарҳи худро нависед:</b>\n\nФикри худро дар бораи хизматрасонӣ нависед ва фиристед.\n\nБекор кардан: /cancel", got="✅ <b>Ташаккур барои шарҳатон!</b>\n\nФикри шумо барои мо хеле муҳим аст. 🙏", rep="💬 <b>Ба шарҳи шумо ҷавоб доданд</b>\n«{q}»\n\n🛡 <b>Diavex Shop:</b> {a}", canc="Бекор карда шуд."),
 "ru": dict(wr="💬 Написать отзыв", ask="💬 <b>Напишите отзыв:</b>\n\nНапишите ваше мнение о нашем сервисе и отправьте.\n\nОтмена: /cancel", got="✅ <b>Спасибо за отзыв!</b>\n\nВаше мнение очень важно для нас. 🙏", rep="💬 <b>На ваш отзыв ответили</b>\n«{q}»\n\n🛡 <b>Diavex Shop:</b> {a}", canc="Отменено."),
 "uz": dict(wr="💬 Sharh yozish", ask="💬 <b>Sharhingizni yozing:</b>\n\nXizmatimiz haqida fikringizni yozib yuboring.\n\nBekor qilish: /cancel", got="✅ <b>Sharhingiz uchun rahmat!</b>\n\nSizning fikringiz biz uchun juda muhim. 🙏", rep="💬 <b>Sharhingizga javob berishdi</b>\n«{q}»\n\n🛡 <b>Diavex Shop:</b> {a}", canc="Bekor qilindi."),
 "en": dict(wr="💬 Write a review", ask="💬 <b>Write your review:</b>\n\nTell us what you think about our service and send it.\n\nCancel: /cancel", got="✅ <b>Thank you for your review!</b>\n\nYour opinion is very important to us. 🙏", rep="💬 <b>Your review received a reply</b>\n«{q}»\n\n🛡 <b>Diavex Shop:</b> {a}", canc="Cancelled."),
}
for _l, _d in _T2.items(): T[_l].update(_d)
_T3 = {
 "tg": dict(rcv="⏳ <b>Пардохти шумо қабул шуд!</b>\n\n💵 Маблағ: <b>{amt} TJS</b>\n🏦 Усул: <b>{method}</b>\n🔢 Дархост #: {no}\n\nСистема тафтишотро анҷом медиҳад, маблағ ба зудӣ ба балансатон илова мешавад ✅",
  okd="✅ <b>Пардохти шумо тасдиқ шуд!</b>\n\n💰 <b>+{amt} TJS</b> ба балансатон илова шуд.\n🆔 Депозит: #{no}",
  rej="❌ <b>Пардохти шумо рад карда шуд.</b>\n\n🔢 Дархост #: {no}\nАгар хато шуда бошад, ба дастгирӣ нависед.", kind_phone="Телефон", kind_card="Корт"),
 "ru": dict(rcv="⏳ <b>Ваш платёж принят!</b>\n\n💵 Сумма: <b>{amt} TJS</b>\n🏦 Способ: <b>{method}</b>\n🔢 Заявка #: {no}\n\nСистема проверяет платёж, сумма скоро поступит на ваш баланс ✅",
  okd="✅ <b>Ваш платёж подтверждён!</b>\n\n💰 <b>+{amt} TJS</b> зачислено на ваш баланс.\n🆔 Депозит: #{no}",
  rej="❌ <b>Ваш платёж отклонён.</b>\n\n🔢 Заявка #: {no}\nЕсли это ошибка, напишите в поддержку.", kind_phone="Телефон", kind_card="Карта"),
 "uz": dict(rcv="⏳ <b>To'lovingiz qabul qilindi!</b>\n\n💵 Summa: <b>{amt} TJS</b>\n🏦 Usul: <b>{method}</b>\n🔢 So'rov #: {no}\n\nTizim tekshiruvni amalga oshiradi, summa tez orada balansingizga qo'shiladi ✅",
  okd="✅ <b>To'lovingiz tasdiqlandi!</b>\n\n💰 <b>+{amt} TJS</b> balansingizga qo'shildi.\n🆔 Depozit: #{no}",
  rej="❌ <b>To'lovingiz rad etildi.</b>\n\n🔢 So'rov #: {no}\nXato bo'lgan bo'lsa, yordamga yozing.", kind_phone="Telefon", kind_card="Karta"),
 "en": dict(rcv="⏳ <b>Your payment has been received!</b>\n\n💵 Amount: <b>{amt} TJS</b>\n🏦 Method: <b>{method}</b>\n🔢 Request #: {no}\n\nThe system is checking it, the amount will be added to your balance shortly ✅",
  okd="✅ <b>Your payment is confirmed!</b>\n\n💰 <b>+{amt} TJS</b> has been added to your balance.\n🆔 Deposit: #{no}",
  rej="❌ <b>Your payment was declined.</b>\n\n🔢 Request #: {no}\nIf this is a mistake, contact support.", kind_phone="Phone", kind_card="Card"),
}
for _l, _d in _T3.items(): T[_l].update(_d)
async def office(who, msg):
    """OFIS: agentlar ishini alohida guruhga yozib boradi. Hech qachon xato bermaydi."""
    cid = getattr(C, "OFFICE_CHAT_ID", 0)
    if not cid: return
    try: await bot.send_message(cid, f"{who}\n{msg}", parse_mode="HTML", disable_web_page_preview=True)
    except Exception: logging.warning("office send failed")
async def auto_note(kind, uid, amount, note=""):
    """Har bir avtomat qabul qilingan to'lov haqida adminga alohida xabar + bugungi hisob. Hech qachon xato bermaydi."""
    try:
        tz = timezone(timedelta(hours=C.TZ_HOURS)); now = datetime.now(tz); k = "autocnt:" + now.strftime("%Y-%m-%d")
        v = D.set_get(k, "0|0"); n, sm = v.split("|"); n = int(n) + 1; sm = float(sm) + float(amount)
        D.q("INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)", (k, f"{n}|{sm:.2f}"))
        u = D.q("SELECT name FROM users WHERE id=?", (uid,)).fetchone()
        nm = H.escape(str((u["name"] if u else "") or "—"))
        await bot.send_message(C.ADMIN_ID, f"✅ <b>Avto qabul #{n}</b> · {kind}\n👤 {nm} · ID <code>{D.cid(uid)}</code>\n💰 <b>+{float(amount):g} TJS</b> balansga qo'shildi\n🕒 {now.strftime('%H:%M:%S')}" + (f"\n{note}" if note else "") + f"\n\n📊 Bugun: <b>{n} ta</b>, jami <b>{sm:g} TJS</b>", parse_mode="HTML")
    except Exception: logging.exception("auto_note")
OPEN_BOT = "🤖 Открыть бот"
def open_btn():
    """Shaxsiy chat uchun: Mini App'ni ochadigan tugma qatori (havola sozlanmagan bo'lsa bo'sh)."""
    url = app_url("/")
    return [[InlineKeyboardButton(text=OPEN_BOT, web_app=WebAppInfo(url=url))]] if url else []
BAL_T = {
 "tg": "💳 Баланси ҳозира: <b>{bal} TJS</b>",
 "ru": "💳 Текущий баланс: <b>{bal} TJS</b>",
 "uz": "💳 Hozirgi balans: <b>{bal} TJS</b>",
 "en": "💳 Current balance: <b>{bal} TJS</b>",
}
NOTE_KIND = {"okd": "top_ok", "dcpaid": "top_ok", "rej": "top_no", "ordrej": "ord_no", "ordwait": "ord_wait"}
def app_note(uid, kind, ref=0, amount=0, title=""):
    """Ilovadagi qo'ng'iroqcha uchun yozuv. Xato bo'lsa ham asosiy ish (pul, buyurtma, bot xabari) to'xtamaydi."""
    try: D.note_add(uid, kind, ref, amount, title)
    except Exception: logging.exception("app_note")
async def tell(uid, key, **kw):
    if key in NOTE_KIND: app_note(uid, NOTE_KIND[key], kw.get("no"), kw.get("amt"))
    if WA.is_web(uid): return   # Email foydalanuvchisiga Telegram orqali yuborib bo'lmaydi
    try:
        l = lang_of(uid); text = T[l][key].format(**kw); kb = None
        if key in ("okd", "dcpaid"):   # balans to'ldirildi: qancha qo'shildi va hozir qancha
            u = D.q("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()
            if u: text += "\n\n" + BAL_T[l].format(bal=f"{u['balance']:.2f}")
            rows = open_btn(); kb = InlineKeyboardMarkup(inline_keyboard=rows) if rows else None
        await bot.send_message(uid, text, parse_mode="HTML", reply_markup=kb)
    except Exception: logging.exception("tell failed")
_T4 = {
 "tg": dict(ordrej="❌ <b>Фармоиши шумо рад карда шуд.</b>\n\n🏷 Фармоиш: #{no}\n💰 <b>+{amt} TJS</b> ба балансатон баргардонида шуд.\nАгар хато шуда бошад, ба дастгирӣ нависед."),
 "ru": dict(ordrej="❌ <b>Ваш заказ отклонён.</b>\n\n🏷 Заказ: #{no}\n💰 <b>+{amt} TJS</b> возвращено на ваш баланс.\nЕсли это ошибка, напишите в поддержку."),
 "uz": dict(ordrej="❌ <b>Buyurtmangiz rad etildi.</b>\n\n🏷 Buyurtma: #{no}\n💰 <b>+{amt} TJS</b> balansingizga qaytarildi.\nXato bo'lgan bo'lsa, yordamga yozing."),
 "en": dict(ordrej="❌ <b>Your order was declined.</b>\n\n🏷 Order: #{no}\n💰 <b>+{amt} TJS</b> has been returned to your balance.\nIf this is a mistake, contact support."),
}
for _l, _d in _T4.items(): T[_l].update(_d)
_T5 = {
 "tg": dict(ordwait="⏳ <b>Фармоиши шумо бекор карда шуд.</b>\n\n🏷 Фармоиш: #{no}\n💰 <b>+{amt} TJS</b> ба балансатон баргардонида шуд.\n🔁 Лутфан, пас аз 5 дақиқа дубора фармоиш диҳед."),
 "ru": dict(ordwait="⏳ <b>Ваш заказ отменён.</b>\n\n🏷 Заказ: #{no}\n💰 <b>+{amt} TJS</b> возвращено на ваш баланс.\n🔁 Пожалуйста, оформите заказ заново через 5 минут."),
 "uz": dict(ordwait="⏳ <b>Buyurtmangiz bekor qilindi.</b>\n\n🏷 Buyurtma: #{no}\n💰 <b>+{amt} TJS</b> balansingizga qaytarildi.\n🔁 Iltimos, 5 daqiqadan so'ng qayta buyurtma qiling."),
 "en": dict(ordwait="⏳ <b>Your order was cancelled.</b>\n\n🏷 Order: #{no}\n💰 <b>+{amt} TJS</b> has been returned to your balance.\n🔁 Please place the order again in 5 minutes."),
}
for _l, _d in _T5.items(): T[_l].update(_d)
class _Pend(dict):
    """Kutilayotgan matn kiritish holati. Kalit: (mijoz-bot ID, foydalanuvchi ID): bitta odam ikki botda yozsa holatlar aralashib ketmasin."""
    def _k(self, uid): return (TN.current().id, uid)
    def __setitem__(self, uid, v): super().__setitem__(self._k(uid), v)
    def pop(self, uid, *d): return super().pop(self._k(uid), *d)
    def get(self, uid, d=None): return super().get(self._k(uid), d)
PEND = _Pend()
def shop_kb(l):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=W[l]["shop"], web_app=WebAppInfo(url=C.MINIAPP_URL))]])
def rstats():
    d = {i: 0 for i in range(1, 6)}
    for x in D.q("SELECT stars, COUNT(*) c FROM ratings WHERE COALESCE(hid,0)=0 GROUP BY stars"): d[x["stars"]] = x["c"]
    n = sum(d.values())
    return {"avg": round(sum(k * v for k, v in d.items()) / n, 1) if n else 0, "count": n, "dist": d}

def lang_of(uid):
    u = D.q("SELECT lang FROM users WHERE id=?", (uid,)).fetchone()
    return u["lang"] if u and u["lang"] in T else "ru"
async def notify(uid, kind, o, nick=""):
    if kind == "done": app_note(uid, "ord_ok", o["id"], o["price"], o["title"] or o["item"])
    if WA.is_web(uid): return   # Email foydalanuvchisiga Telegram orqali yuborib bo'lmaydi
    nick = nick or (o["nick"] if "nick" in o.keys() else "")
    l = lang_of(uid); t = T[l]; e = H.escape
    nk = t["nick"].format(v=e(nick)) if nick else ""
    text = t[kind].format(item=e(o["item"] or o["title"]), game=e(o["game"] or ""), pid=e(str(o["pid"])), oid=o["id"], price=f"{o['price']:.2f}", cur=CUR[l], nick=nk)
    kb = None
    if kind == "done":
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⭐" * n, callback_data=f"rt{o['id']}_{n}")] for n in range(5, 0, -1)])
    try: await bot.send_message(uid, text, parse_mode="HTML", reply_markup=kb)
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)

@dp.callback_query(F.data.startswith("done"))
async def done(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    oid = int(c.data[4:])
    if D.q("UPDATE orders SET status='done' WHERE id=? AND status='pending'", (oid,)).rowcount:
        o = D.q("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        await notify(o["uid"], "done", o); await post_channel(o["id"])
    await c.message.edit_reply_markup(); await c.answer("OK")

@dp.callback_query(F.data.regexp(r"^okw\d+$"))
async def ok_warn(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    tid = c.data[3:]
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Ha, bankda tekshirdim — tasdiqlayman", callback_data=f"ok{tid}")], [InlineKeyboardButton(text="❌ Rad etish", callback_data=f"no{tid}")]] + _frz_rows(tid))
    await c.answer("⚠️ AI bu chekni shubhali topdi. Pulni bank ilovangizda ko'rdingizmi?", show_alert=True)
    try: await c.message.edit_reply_markup(reply_markup=kb)
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)

@dp.callback_query(F.data.regexp(r"^rt\d+_[1-5]$"))
async def rate(c: CallbackQuery):
    oid, n = map(int, c.data[2:].split("_"))
    o = D.q("SELECT * FROM orders WHERE id=? AND uid=? AND status='done'", (oid, c.from_user.id)).fetchone()
    if o and D.q("INSERT OR IGNORE INTO ratings(oid,uid,stars,ts) VALUES(?,?,?,datetime('now'))", (oid, c.from_user.id, n)).rowcount:
        t = T[lang_of(c.from_user.id)]
        await c.message.edit_reply_markup()
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t["wr"], callback_data=f"rv{oid}")]] + open_btn())
        await c.message.answer(t["thx"].format(s="⭐" * n), reply_markup=kb)
        await bot.send_message(C.ADMIN_ID, f"⭐ {n}/5 — #{oid}")
    await c.answer()

# ---------- Yordam (murojaatlar) ----------
SUP_T = {
 "uz": dict(ask="💬 <b>Yordam</b>\n\nMuammo yoki savolingizni yozing — operator javob beradi.\nBekor qilish: /cancel", sent="✅ <b>Murojaatingiz qabul qilindi</b> (#{no}).\nJavob shu yerga va ilovadagi «Yordam» bo'limiga keladi.", reply="💬 <b>Yordamdan javob</b> (#{no})\n\n{text}", write="✍️ Javob yozish", open="📱 Ilovada ochish", rate="⏳ Juda tez yozyapsiz. Biroz kuting.", limit="Ochiq murojaatlaringiz juda ko'p. Avval eskilariga javob kuting."),
 "ru": dict(ask="💬 <b>Поддержка</b>\n\nНапишите вопрос или проблему — оператор ответит.\nОтмена: /cancel", sent="✅ <b>Обращение принято</b> (#{no}).\nОтвет придёт сюда и в раздел «Поддержка» в приложении.", reply="💬 <b>Ответ поддержки</b> (#{no})\n\n{text}", write="✍️ Ответить", open="📱 Открыть в приложении", rate="⏳ Вы пишете слишком быстро. Подождите.", limit="У вас слишком много открытых обращений. Дождитесь ответа по старым."),
 "en": dict(ask="💬 <b>Support</b>\n\nDescribe your question or problem — an operator will reply.\nCancel: /cancel", sent="✅ <b>Your request was received</b> (#{no}).\nThe reply will arrive here and in the app's Support section.", reply="💬 <b>Support reply</b> (#{no})\n\n{text}", write="✍️ Reply", open="📱 Open in app", rate="⏳ You're writing too fast. Please wait.", limit="You have too many open requests. Please wait for replies first."),
 "tg": dict(ask="💬 <b>Дастгирӣ</b>\n\nСавол ё мушкилии худро нависед — оператор ҷавоб медиҳад.\nБекор: /cancel", sent="✅ <b>Дархости шумо қабул шуд</b> (#{no}).\nҶавоб ба ин ҷо ва ба бахши «Дастгирӣ»-и барнома меояд.", reply="💬 <b>Ҷавоби дастгирӣ</b> (#{no})\n\n{text}", write="✍️ Ҷавоб додан", open="📱 Дар барнома кушодан", rate="⏳ Шумо хеле зуд менависед. Интизор шавед.", limit="Дархостҳои кушодаи шумо хеле зиёданд. Аввал ҷавобро интизор шавед."),
}
TK_HITS = {}
def app_url(path="/"):
    """Joriy mijozning Mini App havolasi (?tn=ID avtomatik qo'shiladi)."""
    base = (C._BASE["MINIAPP_URL"] or "").strip().rstrip("/")
    if not base.startswith("https://"): return ""
    u = urllib.parse.urlparse(path if path.startswith("/") else "/" + path)
    qs = urllib.parse.parse_qsl(u.query, keep_blank_values=True)
    if TN.current().id: qs.append(("tn", str(TN.current().id)))
    return base + (u.path or "/") + ("?" + urllib.parse.urlencode(qs) if qs else "")
def _miniapp(path):
    url = app_url(path)
    return WebAppInfo(url=url) if url else None
def tk_admin_kb(tid):
    rows = [[InlineKeyboardButton(text="✍️ Javob", callback_data=f"sa{tid}"), InlineKeyboardButton(text="✅ Yopish", callback_data=f"sc{tid}")],
            [InlineKeyboardButton(text="📜 Tarix", callback_data=f"sv{tid}")]]
    wa = _miniapp(f"/?go=support&t={tid}")
    if wa: rows[1].append(InlineKeyboardButton(text="📱 Ilovada", web_app=wa))
    return InlineKeyboardMarkup(inline_keyboard=rows)
async def tk_notify_admin(tid, uid, name, txt):
    row = D.q("SELECT username FROM users WHERE id=?", (uid,)).fetchone()
    un = (row["username"] if row else "") or ""
    who = f'<a href="tg://user?id={uid}">{H.escape(name or "—")}</a>' + (f" @{H.escape(un)}" if un else "") + f" · <code>{uid}</code>"
    await admin_say(f"💬 <b>Murojaat #{tid}</b>\n👤 {who}\n\n{H.escape(txt[:3500])}", tk_admin_kb(tid))
async def tk_notify_user(tid, uid, txt):
    app_note(uid, "sup", tid, 0, txt)
    if WA.is_web(uid): return   # Email foydalanuvchisiga Telegram orqali yuborib bo'lmaydi
    S_ = SUP_T[lang_of(uid)]
    row = [InlineKeyboardButton(text=S_["write"], callback_data=f"sw{tid}")]
    wa = _miniapp(f"/?go=support&t={tid}")
    if wa: row.append(InlineKeyboardButton(text=S_["open"], web_app=wa))
    try: await bot.send_message(uid, S_["reply"].format(no=tid, text=H.escape(txt)), parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=[row]))
    except Exception: logging.exception("tk_notify_user")
async def sup_text(m, kind, tid):
    uid = m.from_user.id; txt = (m.text or "").strip()[:D.SUP_MAX_LEN]
    if not txt: return
    if kind == "sa":
        if uid != C.ADMIN_ID: return
        owner = D.tk_add(tid, "a", txt)
        if not owner or owner == -1: return await m.answer("❌ Murojaat topilmadi")
        await tk_notify_user(tid, owner, txt)
        return await m.answer(f"✅ #{tid} ga yuborildi")
    S_ = SUP_T[lang_of(uid)]
    if is_blocked(uid): return
    if _rl(TK_HITS, uid, 8): return await m.answer(S_["rate"])
    D.user(uid, m.from_user.full_name)
    if tid:
        r = D.tk_add(tid, "u", txt, uid)
        if r == -1: return await m.answer(S_["limit"])
        if not r: tid = 0
    if not tid:
        tid = D.tk_new(uid, txt)
        if tid == -1: return await m.answer(S_["limit"])
    await m.answer(S_["sent"].format(no=tid), parse_mode="HTML")
    await tk_notify_admin(tid, uid, m.from_user.full_name, txt)
@dp.callback_query(F.data == "sup")
async def sup_cb(c: CallbackQuery):
    if is_blocked(c.from_user.id): return await c.answer()
    PEND[c.from_user.id] = ("su", 0)
    await c.message.answer(SUP_T[lang_of(c.from_user.id)]["ask"], parse_mode="HTML"); await c.answer()
@dp.message(Command("support"))
async def support_cmd(m: Message):
    uid = m.from_user.id
    if uid == C.ADMIN_ID:
        rows = D.tk_list_admin()[:15]
        if not rows: return await m.answer("📭 Murojaat yo'q")
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
            text=("🔴" if t["a_unread"] else "✅" if t["closed"] else "⏳") + f" #{t['id']} · {(t['uname'] or '—')[:18]}" + (f" ({t['a_unread']})" if t["a_unread"] else ""),
            callback_data=f"sv{t['id']}")] for t in rows])
        return await m.answer(f"💬 <b>Yordam</b> — yangi xabarlar: <b>{D.tk_unread_admin()}</b>", parse_mode="HTML", reply_markup=kb)
    if is_blocked(uid): return
    PEND[uid] = ("su", 0); await m.answer(SUP_T[lang_of(uid)]["ask"], parse_mode="HTML")
@dp.callback_query(F.data.regexp(r"^sw\d+$"))
async def sup_write(c: CallbackQuery):
    tid = int(c.data[2:])
    if D.q("SELECT 1 FROM tickets WHERE id=? AND uid=?", (tid, c.from_user.id)).fetchone():
        PEND[c.from_user.id] = ("su", tid)
        await c.message.answer(SUP_T[lang_of(c.from_user.id)]["ask"], parse_mode="HTML")
    await c.answer()
@dp.callback_query(F.data.regexp(r"^sa\d+$"))
async def sup_reply_cb(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    PEND[C.ADMIN_ID] = ("sa", int(c.data[2:]))
    await c.message.answer(f"↩ #{c.data[2:]} ga javob — matn yuboring (yoki /cancel)"); await c.answer()
@dp.callback_query(F.data.regexp(r"^sc\d+$"))
async def sup_close_cb(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    ok = D.tk_close(int(c.data[2:]))
    await c.answer("✅ Yopildi" if ok else "Allaqachon yopiq")
    try: await c.message.edit_reply_markup()
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
@dp.callback_query(F.data.regexp(r"^sv\d+$"))
async def sup_view_cb(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    tid = int(c.data[2:]); g = D.tk_get(tid)
    if not g: return await c.answer("Topilmadi")
    t, msgs = g
    body = "\n\n".join(("👤 " if x["frm"] == "u" else "🛟 ") + H.escape(x["text"][:600]) for x in msgs[-8:])
    await c.message.answer(f"📜 <b>Murojaat #{tid}</b> · {H.escape(t['uname'] or '—')} · <code>{t['uid']}</code>\n\n{body}"[:4000], parse_mode="HTML", reply_markup=tk_admin_kb(tid)); await c.answer()

@dp.callback_query(F.data.regexp(r"^rv\d+$"))
async def rv(c: CallbackQuery):
    oid = int(c.data[2:])
    if D.q("SELECT 1 FROM ratings WHERE oid=? AND uid=? AND text=''", (oid, c.from_user.id)).fetchone():
        PEND[c.from_user.id] = ("u", oid)
        await c.message.edit_reply_markup()
        await c.message.answer(T[lang_of(c.from_user.id)]["ask"], parse_mode="HTML")
    await c.answer()

@dp.callback_query(F.data.regexp(r"^rp\d+$"))
async def rp(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    PEND[C.ADMIN_ID] = ("a", int(c.data[2:]))
    await c.message.answer(f"↩ Reply to review #{c.data[2:]} — send text (or /cancel)")
    await c.answer()

@dp.message(Command("cancel"))
async def cancel(m: Message):
    PEND.pop(m.from_user.id, None)
    await m.answer(T[lang_of(m.from_user.id)]["canc"])

@dp.message(F.text & ~F.text.startswith("/"))
async def text_in(m: Message):
    p = PEND.pop(m.from_user.id, None)
    if not p: return
    kind, oid = p; uid = m.from_user.id; txt = m.text.strip()[:500]
    if kind in ("su", "sa"): return await sup_text(m, kind, oid)
    if kind == "u":
        if D.q("UPDATE ratings SET text=? WHERE oid=? AND uid=? AND text=''", (txt, oid, uid)).rowcount:
            await m.answer(T[lang_of(uid)]["got"], parse_mode="HTML", reply_markup=shop_kb(lang_of(uid)))
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩ Reply", callback_data=f"rp{oid}")]])
            await bot.send_message(C.ADMIN_ID, f"💬 #{oid} — {H.escape(m.from_user.full_name)}:\n{H.escape(txt)}", parse_mode="HTML", reply_markup=kb)
    elif uid == C.ADMIN_ID:
        r = D.q("SELECT * FROM ratings WHERE oid=?", (oid,)).fetchone()
        if r:
            D.q("UPDATE ratings SET reply=? WHERE oid=?", (txt, oid))
            l = lang_of(r["uid"])
            try: await bot.send_message(r["uid"], T[l]["rep"].format(q=H.escape(r["text"] or ""), a=H.escape(txt)), parse_mode="HTML", reply_markup=shop_kb(l))
            except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
            await m.answer("✅ Sent")

@dp.callback_query(F.data.regexp(r"^(od|or|ow)\d+$"))
async def order_decide(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    oid = int(c.data[2:]); okay = c.data.startswith("od"); wait = c.data.startswith("ow"); done = False
    if wait:   # keyinga qoldirish: pul qaytadi, mijozga "5 daqiqadan so'ng qayta buyurtma qiling"
        o = D.cancel_order(oid)
        if o: done = True; await tell(o["uid"], "ordwait", no=oid, amt=f"{o['price']:.2f}")
    elif okay:
        if D.q("UPDATE orders SET status='done' WHERE id=? AND status='pending'", (oid,)).rowcount:
            o = D.q("SELECT * FROM orders WHERE id=?", (oid,)).fetchone(); done = True; await notify(o["uid"], "done", o); await post_channel(o["id"])
    else:
        o = D.cancel_order(oid)
        if o: done = True; await tell(o["uid"], "ordrej", no=oid, amt=f"{o['price']:.2f}")
    try:
        if done: await c.message.edit_text((c.message.html_text or "") + ("\n\n✅ <b>Bajarildi</b>" if okay else "\n\n⏳ <b>Keyinga qoldirildi (pul qaytarildi, mijozga 5 daqiqa kutish xabari yuborildi)</b>" if wait else "\n\n❌ <b>Rad etildi (pul qaytarildi)</b>"), parse_mode="HTML")
        else: await c.message.edit_reply_markup()
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    await c.answer("OK" if done else "—")

@dp.message(Command("pending"))
async def pending_cmd(m: Message):
    if m.from_user.id != C.ADMIN_ID: return
    rows = D.q("SELECT o.*, u.name uname FROM orders o JOIN users u ON u.id=o.uid WHERE o.status='pending' ORDER BY o.id LIMIT 20").fetchall()
    n = D.q("SELECT COUNT(*) c FROM topups WHERE status='pending'").fetchone()["c"]
    pr = D.q("SELECT COUNT(*) c FROM orders WHERE status='processing'").fetchone()["c"]
    await m.answer(f"⏳ Kutilayotgan buyurtmalar: {len(rows)}\n🤖 Avto jarayonda: {pr}\n⏳ Kutilayotgan to'lovlar: {n} (ularning cheki o'z xabarida, tugmalari bilan)")
    for x in D.q("SELECT t.*, u.name uname FROM topups t LEFT JOIN users u ON u.id=t.uid WHERE t.status='pending' ORDER BY t.id LIMIT 20").fetchall():
        await m.answer(f"💳 <b>Balans to'ldirish #{x['id']}</b>\n💵 {x['amount']:g} TJS · {H.escape(x['method'] or '—')}\n🆔 ID: <code>{D.cid(x['uid'])}</code>\n👤 {H.escape(x['uname'] or '—')}\n🕒 {to_local(x['ts'])}", parse_mode="HTML", reply_markup=rcpt_kb(x["id"]))
    for o in rows:
        prod = (o["title"] or "")[len(o["game"] or ""):].strip() or (o["item"] or "")
        await m.answer(order_caption(o["id"], o["game"] or "", prod, o["pid"], o["price"], o["uid"], o["uname"] or "—", "—", to_local(o["ts"]), o["nick"] or ""), parse_mode="HTML", reply_markup=order_kb(o["id"]))

async def say_chunks(m, lines):
    buf = ""
    for ln in lines:
        if len(buf) + len(ln) > 3500: await m.answer(buf, parse_mode="HTML"); buf = ""
        buf += ln + "\n"
    if buf: await m.answer(buf, parse_mode="HTML")
def pline(p):
    return f"<code>{H.escape(str(p.get('product_id')))}</code> · {H.escape(str(p.get('category_id', '')))} {H.escape(str(p.get('region', '')))} · {H.escape(str(p.get('name') or p.get('title')))} · ${p.get('price_usd')}"

@dp.message(Command("dx"))
async def dx_cmd(m: Message):
    if m.from_user.id != C.ADMIN_ID: return
    if not DX.enabled(): return await m.answer("Donatix ulanmagan (Render'da DONATIX_KEY yo'q).")
    st, bd = await DX.call("GET", "/balance")
    if st == 200 and bd and bd.get("ok"):
        try: bal_txt = "$%.2f" % float(bd["balance"])
        except Exception: bal_txt = "javob tushunarsiz"
    else:
        bal_txt = f"❌ HTTP {st} {H.escape(DX.err_code(bd))}\n👉 {H.escape(DX.hint(st, DX.err_code(bd)))}"
    pr = D.q("SELECT COUNT(*) c FROM orders WHERE status='processing'").fetchone()["c"]
    if not C.DONATIX_KEY: bal_txt = "— (kalit yo'q)"
    ab = await DX.az_balance() if DX.az_enabled() else None
    az_txt = (f"\n💰 Almaz TJ balans: {ab:.2f} TJS" if ab is not None else ("\n💰 Almaz TJ balans: ❌ olinmadi" if DX.az_enabled() else ""))
    await m.answer(f"🤖 Donatix avto: <b>{'yoqilgan' if DXSTATE['on'] else 'to‘xtatilgan'}</b>\n💰 Donatix balans: {bal_txt}{az_txt}\n🔗 Bog'langan mahsulotlar: {D.dx_count()}\n⏳ Jarayondagi buyurtmalar: {pr}\n\n/dxsync · /dxcats · /dxfind matn · /dxcat o'yin kategoriya · /dxpause · /dxresume", parse_mode="HTML")


# ---------- PLATFORMA BOSHQARUVI (faqat sizning o'z botingizda) ----------
def _super(m): return TN.current().id == 0 and m.from_user.id == C.ADMIN_ID
@dp.message(Command("tn"))
async def tn_list(m: Message):
    """/tn — barcha mijozlar: ID, bot, holat, ulgurji balans, ustama."""
    if not _super(m): return
    with TN._ml: rows = TN._m.execute("SELECT * FROM tenants WHERE status!='deleted' ORDER BY id").fetchall()
    if not rows: return await m.answer("Mijozlar hali yo'q.")
    txt = "\n".join(f"#{r['id']} @{r['bot_username']} · {r['status']} · 💰{diavex_balance(r['owner_uid']):.2f} · ustama {r['markup'] if r['markup'] is not None else 0}% · egasi {r['owner_uid']}" for r in rows)
    await m.answer(f"<b>Mijozlar ({len(rows)})</b>\n{H.escape(txt)}\n\nStandart mijoz ustamasi (narx qo'ymaganlarga): <b>{TN.pcfg_get('tn_margin', '10')}%</b>\n"
                   "/tnpause ID · /tnresume ID\n/tnfund ID SUMMA (mijoz egasining DIAVEX SHOP balansiga qo'shadi, manfiy ham mumkin)\n/tnmarkup ID FOIZ (ulgurji narxga qo'shimcha)\n/tnmargin FOIZ (standart sotuv ustamasi)", parse_mode="HTML")
def _args(m, n):
    p = (m.text or "").split()[1:]
    try: return [float(x) for x in p[:n]] if len(p) >= n else None
    except Exception: return None
@dp.message(Command("tnpause"))
async def tn_pause(m: Message):
    a = _args(m, 1)
    if not _super(m) or not a: return
    t = TN.get(int(a[0]))
    if not t: return await m.answer("Topilmadi.")
    TN.set_status(t.id, "paused")
    try: await bot_of(t).delete_webhook()
    except Exception: logging.exception("tnpause")
    await m.answer(f"⏸ #{t.id} @{t.bot_username} to'xtatildi.")
@dp.message(Command("tnresume"))
async def tn_resume(m: Message):
    a = _args(m, 1)
    if not _super(m) or not a: return
    TN.set_status(int(a[0]), "active"); t = TN.get(int(a[0]))
    if not t: return await m.answer("Topilmadi.")
    await m.answer(f"▶ #{t.id} yoqildi. Webhook: {'ok' if await set_webhook(t) else 'XATO'}")
@dp.message(Command("tnfund"))
async def tn_fund(m: Message):
    a = _args(m, 2)
    if not _super(m) or not a: return
    t = TN.get(int(a[0]))
    if not t: return await m.answer("❌ Mijoz topilmadi.")
    with TN.use(TN.OWNER): D.user(t.owner_uid, ""); nb = D.credit(t.owner_uid, round(a[1], 2), "Admin adjustment")
    await m.answer("❌ Balans yetmaydi." if nb is None else f"✅ #{t.id} (egasi {t.owner_uid}) DIAVEX SHOP balansi: {nb:.2f}")
@dp.message(Command("tnmarkup"))
async def tn_markup(m: Message):
    a = _args(m, 2)
    if not _super(m) or not a or not (0 <= a[1] <= 300): return
    with TN._ml: TN._m.execute("UPDATE tenants SET markup=? WHERE id=?", (a[1], int(a[0])))
    TN.get(int(a[0])); await m.answer(f"✅ #{int(a[0])} ulgurji narxga qo'shimcha: {a[1]}%")
@dp.message(Command("tnmargin"))
async def tn_margin_cmd(m: Message):
    a = _args(m, 1)
    if not _super(m) or not a or not (0 <= a[0] <= 300): return
    TN.pcfg_set("tn_margin", a[0]); await m.answer(f"✅ Standart sotuv ustamasi: {a[0]}%")

@dp.message(Command("dxpause"))
async def dx_pause(m: Message):
    if m.from_user.id == C.ADMIN_ID: DXSTATE["on"] = False; await m.answer("⏸ Avto to'xtatildi: hamma buyurtma qo'lda keladi. /dxresume bilan yoqing.")
@dp.message(Command("dxresume"))
async def dx_resume(m: Message):
    if m.from_user.id == C.ADMIN_ID: DXSTATE["on"] = True; await m.answer("▶ Avto yoqildi.")

@dp.message(Command("ofis"))
async def ofis_cmd(m: Message):
    if not _super(m): return   # ofis guruhi va agentlar faqat platforma egasiniki
    ok = lambda b: "✅" if b else "❌"
    cid = getattr(C, "OFFICE_CHAT_ID", 0)
    ai = bool(C.GEMINI_KEY or C.ANTHROPIC_KEY)
    now = datetime.now(timezone(timedelta(hours=C.TZ_HOURS))); v = D.set_get("autocnt:" + now.strftime("%Y-%m-%d"), "0|0").split("|")
    led = D.q("SELECT COUNT(*) c FROM dc_ledger WHERE ts>?", (time.time() - 86400,)).fetchone()["c"]
    lt = D.q("SELECT MAX(ts) t FROM dc_ledger").fetchone()["t"]
    last = "hali birorta ham kelmagan ❌" if not lt else (f"{int((time.time() - lt) // 60)} daqiqa oldin" if time.time() - lt < 7200 else f"{(time.time() - lt) / 3600:.1f} soat oldin")
    sent = "yuborilmadi"
    if cid:
        try: await bot.send_message(cid, "🏢 <b>Ofis tekshiruvi</b>\nAgent 1 va Agent 2 shu guruhga yozib boradi.", parse_mode="HTML"); sent = "guruhga test xabar yuborildi ✅"
        except Exception as e: sent = f"❌ guruhga yozib bo'lmadi: {H.escape(str(e))[:120]} (bot guruhda bormi? ID to'g'rimi?)"
    await m.answer(f"<b>🏢 Ofis holati</b>\n{ok(cid)} OFFICE_CHAT_ID: <code>{cid or 'yo`q'}</code> — {sent}\n{ok(C.DC_WEBHOOK_SECRET)} DC_WEBHOOK_SECRET\n{ok(C.DC_ADMIN_PHONE)} DC_ADMIN_PHONE\n{ok(C.DC_AUTO)} DC avto (Agent 1)\n{ok(ai)} AI kalit (Agent 2)\n{ok(getattr(C, 'AUTO_RECEIPT', True))} AUTO_RECEIPT\n\n📲 MacroDroid'dan oxirgi bildirishnoma: <b>{last}</b>\n📒 Oxirgi 24 soatda daftarga yozilgan bildirishnoma: <b>{led}</b>\n✅ Bugun avto qabul: <b>{v[0]} ta</b>, {v[1]} TJS", parse_mode="HTML")

@dp.message(Command("azlist"))
async def az_list(m: Message):
    if not _super(m) or not DX.az_enabled(): return   # ta'minotchi (Almaz) ro'yxati faqat platforma egasiga: mijoz botlarida yopiq
    await DX._az_all(True)
    import collections
    cnt = collections.Counter(p["gk"] for p in await DX._az_all())
    lines = ["<b>Almaz TJ o'yinlari</b> (mahsulot soni):"] + [f"• {H.escape(DX._GK[k][1])}: {n}" for k, n in cnt.most_common()]
    miss = [g[1] for g in DX._G if g[0] not in cnt]
    if miss: lines.append("❌ Topilmadi: " + ", ".join(H.escape(x) for x in miss))
    un = DX.az_unmatched()
    if un: lines += ["", f"<b>Hech qaysi o'yinga ulanmagan ({len(un)}):</b>"] + [H.escape(" | ".join(str(x) for x in u if x)) for u in un[:40]]
    if not cfg_rate(): lines.append("\n⚠ Kurs (USD_TJS) yozilmagan: narxlar chiqmaydi")
    await say_chunks(m, lines)
@dp.message(Command("dxcats"))
async def dx_cats(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID or not DX.enabled(): return
    cats = await DX.categories()
    if not cats: return await m.answer("Kategoriyalar olinmadi.\n" + H.escape(DX.last_error_text()))
    f = (command.args or "").strip().lower()
    if f: cats = [c for c in cats if f in str(c.get("category_id") or c.get("id") or "").lower() or f in str(c.get("name") or c.get("title") or "").lower()]
    if not cats: return await m.answer("Mos kategoriya yo'q. Boshqa so'z bilan urinib ko'ring: /dxcats free")
    await say_chunks(m, [f"<code>{H.escape(str(c.get('category_id') or c.get('id')))}</code> — {H.escape(str(c.get('name') or c.get('title') or ''))}" for c in cats[:60]])

@dp.message(Command("dxfind"))
async def dx_find_cmd(m: Message, command: CommandObject):   # (pastdagi dx_find(gid, iid) yordamchi funksiyasi bilan nomi to'qnashmasin)
    if m.from_user.id != C.ADMIN_ID or not DX.enabled(): return
    q = (command.args or "").strip()
    if not q: return await m.answer("Ishlatish: /dxfind ff")
    items = await DX.products(q=q, pages=1, limit=60)
    if not items: return await m.answer("Hech narsa topilmadi.\n" + H.escape(DX.last_error_text()), parse_mode="HTML")
    await say_chunks(m, [pline(p) for p in items])

@dp.message(Command("dxset"))
async def dx_set_cmd(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID or not DX.enabled(): return
    a = (command.args or "").split()
    if len(a) != 3: return await m.answer("Ishlatish: /dxset item_id REGION product_id\nRegion yo'q bo'lsa - yozing. Misol: /dxset ff0 GLOBAL topup-3f9a1c2b7d")
    item_id, rg, sku = a[0], ("" if a[1] == "-" else a[1].upper()), a[2]
    if not any(it["id"] == item_id for g in C.CATALOG["games"] for items in g["tabs"].values() for it in items):
        return await m.answer("❌ Bunday item_id yo'q (catalog.json dagi id, masalan ff0, pu1).")
    p = await DX.product(sku, fresh=True)
    if not p: return await m.answer("❌ Donatix'da bunday product_id topilmadi.")
    D.dx_set(item_id, rg, sku)
    await m.answer(f"✅ {item_id} [{rg or '—'}] → {H.escape(str(p.get('name') or p.get('title')))} (${p.get('price_usd')})", parse_mode="HTML")

@dp.message(Command("dxauto"))
async def dx_auto(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID or not DX.enabled(): return
    a = (command.args or "").split()
    g = next((x for x in C.CATALOG["games"] if a and x["id"] == a[0]), None)
    if not g: return await m.answer("Ishlatish: /dxauto o'yin_id [kategoriya_id]\nO'yinlar: " + ", ".join(x["id"] for x in C.CATALOG["games"]))
    cat = a[1] if len(a) > 1 else C.DX_CATEGORIES.get(g["id"])
    prods = await DX.products(category=cat)
    if not prods:   # kategoriya id noto'g'ri bo'lsa, qidiruv orqali topamiz
        found = await DX.products(q=(a[1] if len(a) > 1 else C.DX_QUERIES.get(g["id"], g["name"])))
        cats = sorted({str(p.get("category_id")) for p in found})
        if len(cats) == 1: prods = found
        elif cats: return await m.answer("Bir nechta kategoriya topildi:\n" + "\n".join(cats[:25]) + f"\n\nBittasini tanlab yozing: /dxauto {g['id']} kategoriya_id")
    if not prods: return await m.answer("Mahsulot topilmadi. /dxcats ff kabi yozib kategoriya idsini toping.\n" + H.escape(DX.last_error_text()), parse_mode="HTML")
    def qty(p):
        mm = re.search(r"\d+", str(p.get("name") or p.get("title") or "")); return int(mm.group()) if mm else None
    idx = {}
    for p in prods: idx.setdefault((str(p.get("region") or "").upper(), qty(p)), p)
    ok = 0; miss = []
    for items in g["tabs"].values():
        for it in items:
            mm = re.match(r"\s*(\d+)", it["name"])
            if not mm: miss.append(f"{it['id']} ({it['name']})"); continue
            n = int(mm.group(1))
            for rg in (g.get("regions") or [""]):
                p = idx.get((rg.upper(), n)) or (next((v for (r_, q_), v in idx.items() if q_ == n), None) if rg == "" else None)
                if p and p.get("product_id"): D.dx_set(it["id"], rg, p["product_id"]); ok += 1
                else: miss.append(f"{it['id']} {rg}".strip())
    await m.answer(f"✅ Bog'landi: {ok}\n❌ Topilmadi: {len(miss)}\n" + ", ".join(miss[:50]) + "\n\nTopilmaganlarni /dxfind va /dxset bilan qo'lda bog'lang. Narxlarni /dxfind da tekshiring!")
    if ok == 0:   # paket o'lchamlari mos kelmadi (masalan Donatix 100, bizda 110): Donatix ro'yxatini ko'rsatamiz
        await m.answer("ℹ️ Donatix'dagi paketlar (bizniki bilan o'lchami farq qilishi mumkin):", parse_mode="HTML")
        await say_chunks(m, [pline(p) for p in prods[:30]])

@dp.message(Command("dxsync"))
async def dx_sync_cmd(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID or not DX.enabled(): return
    await m.answer("🔄 Donatix'dan olinyapti...")
    rep = await dx_sync((command.args or "").strip() or None)
    lines = []
    for gid, v in rep.items():
        if isinstance(v, tuple):
            n, regs, r, src = v
            lines.append(f"✅ <b>{H.escape(gid)}</b>: {n} ta" + (f" ({', '.join(regs)}) · region manbasi: {src}" if regs else " · ⚠ region topilmadi, /dxraw products?kind=topup&limit=2 natijasini yuboring") + f"\n    namuna: {H.escape(str(r[4]))} → ${r[7]} → <b>{dx_price_tjs(r[7])}</b> TJS")
        else: lines.append(f"❌ <b>{H.escape(gid)}</b>: {H.escape(str(v))}")
    await say_chunks(m, lines + ["", f"Ustama: +{cfg_markup() * 100:g}%" + (" (aksiya!)" if promo_on() else "") + f" · kurs: {cfg_rate():g}", "Topilmaganlar uchun: /dxcats so'z va /dxcat o'yin_id kategoriya"])

@dp.message(Command("dximport"))
async def dx_import_cmd(m: Message):
    if m.from_user.id != C.ADMIN_ID or not DX.enabled(): return
    await m.answer("🔄 Donatix'dagi barcha o'yinlar olinyapti (1-2 daqiqa ketishi mumkin)...")
    try: rep = await dx_import(True)
    except Exception as e:
        logging.exception("dximport"); return await m.answer(f"❌ xato: {e}")
    if "_" in rep: return await m.answer(rep["_"])
    await m.answer(f"✅ Yangi o'yinlar: {rep['new']} · yangilandi: {rep['upd']} · mahsulotlar: {rep['rows']} ta"
                   + (f"\n🗑 Avval o'chirilgan (o'tkazib yuborildi): {rep['skip']}" if rep["skip"] else "")
                   + "\n\nKerak bo'lmaganlarini Mini App → admin panel → o'yin → «O'chirish» bilan olib tashlang.")

@dp.message(Command("dxcat"))
async def dx_cat_set(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID: return
    a = (command.args or "").split()
    if len(a) != 2 or not any(x["id"] == a[0] for x in all_games()):
        return await m.answer("Ishlatish: /dxcat o'yin_id kategoriya_id\nO'yinlar: " + ", ".join(x["id"] for x in all_games()))
    D.dxgame_set(a[0], a[1], a[1]); await m.answer(f"✅ {a[0]} → {a[1]}. Endi /dxsync {a[0]} yozing.")

@dp.message(Command("dxraw"))
async def dx_raw(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID or not DX.enabled(): return
    p = (command.args or "").strip().lstrip("/")
    if not p or ".." in p: return await m.answer("Ishlatish: /dxraw glory/regions")
    p = urllib.parse.quote(p, safe="/?&=:,._-%+")   # kirill harflar ham ishlasin (q=клан)
    st, d = await DX.call("GET", "/" + p)
    await m.answer(H.escape(f"HTTP {st}\n" + json.dumps(d, ensure_ascii=False)[:3500]), parse_mode="HTML")

BK = {}   # mijoz ID -> zaxira holati
async def backup_db(force=False):
    """Baza o'zgargan bo'lsa (kamida 45 soniyada bir marta) nusxasini admin chatidagi qadalgan xabarga yangilaydi."""
    bk = BK.setdefault(TN.current().id, {"changes": -1, "t": 0.0, "mid": None})
    ch = D.db.total_changes
    if bk.get("blocked") and not force: return False
    if not force and (ch == bk["changes"] or time.time() - bk["t"] < 8): return False
    path = f"/tmp/diavex-backup-t{TN.current().id}.db"; D.snapshot(path)
    try: os.chmod(path, 0o600)
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    name = "diavex-backup-" + datetime.now(timezone(timedelta(hours=C.TZ_HOURS))).strftime("%Y%m%d-%H%M") + ".db"
    cap = "💾 Baza zaxirasi. O'chirmang va qadalgan holda qoldiring: server qayta ishga tushganda balans va buyurtmalar shundan tiklanadi."
    mid = bk["mid"]
    if not mid:
        try:
            pm = getattr(await bot.get_chat(C.ADMIN_ID), "pinned_message", None)
            if pm and pm.document and str(pm.document.file_name or "").startswith("diavex-backup"): mid = pm.message_id
        except Exception: logging.warning("backup: qadalgan xabar topilmadi")
        if mid and not force and D.q("SELECT COUNT(*) c FROM users").fetchone()["c"] <= 1 and "TIKLANDI" not in str(persist.STATUSES.get(TN.current().id, "")) and "bor" not in str(persist.STATUSES.get(TN.current().id, "")):
            bk["blocked"] = True   # baza bo'sh, zaxira esa bor: ustidan yozib yubormaymiz
            try: await bot.send_message(C.ADMIN_ID, "⚠️ Baza bo'sh ishga tushdi va zaxira tiklanmadi. Eski zaxira o'chirilmadi. Qadalgan zaxira xabarini o'chirmang va Render'da servisni qayta ishga tushiring (Manual Deploy). Kerak bo'lsa /backup bilan majburan yangilang.")
            except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
            return False
    sent = None
    if mid:
        try:
            await bot.edit_message_media(chat_id=C.ADMIN_ID, message_id=mid, media=InputMediaDocument(media=FSInputFile(path, filename=name), caption=cap)); sent = mid
        except Exception as e:
            if "not modified" in str(e).lower(): sent = mid
            else: logging.warning("backup: xabarni yangilab bo'lmadi (%s), yangisi yuboriladi", e)
    if not sent:
        msg = await bot.send_document(C.ADMIN_ID, FSInputFile(path, filename=name), caption=cap, disable_notification=True)
        try: await bot.pin_chat_message(C.ADMIN_ID, msg.message_id, disable_notification=True)
        except Exception: logging.exception("backup: qadab bo'lmadi")
        sent = msg.message_id
    bk.update(changes=ch, t=time.time(), mid=sent); return True
GD_ERR = {"t": 0.0}
async def gd_backup(force=False):
    """Google Drive zaxirasi (sozlangan bo'lsa): baza o'zgargan bo'lsa, kamida 60 soniyada bir marta. Qaytaradi: None (kerak emas) | 'ok' | xato matni."""
    if not GD.enabled(): return None
    bk = BK.setdefault(TN.current().id, {"changes": -1, "t": 0.0, "mid": None})
    ch = D.db.total_changes
    if not force and (ch == bk.get("gch") or time.time() - bk.get("gt", 0.0) < 60 or bk.get("blocked")): return None
    st = str(persist.STATUSES.get(TN.current().id, ""))
    if not force and D.q("SELECT COUNT(*) c FROM users").fetchone()["c"] <= 1 and "TIKLANDI" not in st and "bor" not in st:
        return None   # baza bo'sh: Drive'dagi eski zaxira ustidan yozib yubormaymiz
    path = f"/tmp/diavex-gd-t{TN.current().id}.db"; D.snapshot(path)
    try: os.chmod(path, 0o600)
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    try:
        await asyncio.to_thread(GD.upload, f"diavex-backup-t{TN.current().id}.db", path)
        bk.update(gch=ch, gt=time.time()); return "ok"
    except Exception as e:
        bk["gt"] = time.time()
        logging.warning("gdrive zaxira xatosi: %r", e)
        if time.time() - GD_ERR["t"] > 21600 and TN.current().id == 0:   # 6 soatda bir marta ogohlantiradi
            GD_ERR["t"] = time.time()
            try: await bot.send_message(C.ADMIN_ID, f"⚠️ Google Drive zaxirasi ishlamadi: {e}"[:400] + "\nTelegram zaxirasi ishlashda davom etadi. Agar xato 'invalid_grant' bo'lsa, GDRIVE_REFRESH_TOKEN ni yangidan oling.")
            except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
        return repr(e)
async def bk_worker():
    while True:
        for t in TN.active():
            try:
                async with TN.use(t): await backup_db(); await gd_backup()
            except Exception: logging.exception("bk_worker t%s", t.id)
        await asyncio.sleep(10)

@dp.message(Command("backup"))
async def backup_cmd(m: Message):
    if m.from_user.id != C.ADMIN_ID: return
    try:
        await backup_db(force=True); g = await gd_backup(force=True)
        await m.answer("✅ Zaxira yangilandi (qadalgan xabarga qarang)." + ("" if g is None else (" Google Drive ✅" if g == "ok" else f" Google Drive ❌ {g[:300]}")))
    except Exception as e: await m.answer(f"❌ Zaxira xatosi: {H.escape(repr(e))[:300]}")

class SuperOnlyMW(BaseMiddleware):
    """/dx... buyruqlari platforma egasining Donatix kaliti bilan ishlaydi: mijozlar (tenant) ularni ishlata olmaydi."""
    async def __call__(self, handler, event, data):
        tx = (getattr(event, "text", None) or "").lstrip()
        if TN.current().id != 0 and re.match(r"^/dx", tx, re.I): return None
        return await handler(event, data)
dp.message.outer_middleware(SuperOnlyMW())

async def on_error(event):
    logging.exception("bot error: %s", getattr(event, "exception", event)); return True
try: dp.error()(on_error)
except Exception: logging.warning("error handler not registered")

# ---------- API ----------
def check_init(raw: str):
    """Telegram initData imzosini tekshiradi (soxta so'rovlardan himoya)."""
    try:
        d = dict(parse_qsl(raw, keep_blank_values=True)); h = d.pop("hash")
        s = "\n".join(f"{k}={v}" for k, v in sorted(d.items()))
        key = hmac.new(b"WebAppData", C.BOT_TOKEN.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(hmac.new(key, s.encode(), hashlib.sha256).hexdigest(), h): return None
        if time.time() - int(d["auth_date"]) > C.INIT_MAX_AGE: return None   # standart 1 soat (INIT_MAX_AGE env): initData oqib ketsa, ishlatish muddati qisqa
        u = json.loads(d["user"])
        return u if isinstance(u, dict) and isinstance(u.get("id"), int) and not u.get("is_bot") else None
    except Exception: return None

hits = {}; whits = {}; bad_auth = {}; cat_hits = {}
def client_ip(req):
    """X-Forwarded-For ning OXIRIDAN (bizning proksi qo'shgan) qiymat. Birinchi qiymatni mijoz o'zi yozishi mumkin, shuning uchun unga ishonilmaydi."""
    xs = [x.strip() for x in req.headers.get("X-Forwarded-For", "").split(",") if x.strip()]
    ip = xs[-C.PROXY_HOPS] if len(xs) >= C.PROXY_HOPS else (xs[0] if xs else (req.remote or "?"))
    return ip[:45]
def _rl(store, k, lim):
    now = time.time()
    if len(store) > 20000:   # xotira to'lib ketmasin: avval eskilarni, kerak bo'lsa eng eski yarmini o'chiramiz (hammaning cheklovini nolga tushirmaymiz)
        for kk in [kk for kk, v in store.items() if not v or now - v[-1] >= 60]: store.pop(kk, None)
        if len(store) > 20000:
            for kk in sorted(store, key=lambda z: store[z][-1])[:10000]: store.pop(kk, None)
    store[k] = [x for x in store.get(k, []) if now - x < 60] + [now]
    return len(store[k]) > lim

# ---------- IKKI MARTA O'TISHDAN HIMOYA (ikki marta bosish, VPN/tarmoq takrori) ----------
GUARD = ("/api/order", "/api/topup", "/api/receipt", "/api/promo", "/api/mk/new", "/api/mk/buy")
BUSY = set(); IDEM = {}   # BUSY: hozir buyurtma/to'lov bajarilayotgan mijozlar; IDEM: (uid, yo'l, X-Rid) -> [vaqt, javob, status]
async def guarded(req, handler):
    uid = req["u"]["id"]; now = time.time(); rid = req.headers.get("X-Rid", "")[:64]
    bk = (TN.current().id, uid)   # mijoz-bot bo'yicha ajratiladi: bir odam ikki botda bir vaqtda buyurtma bersa bir-birini to'sib qo'ymasin
    for k in [k for k, v in IDEM.items() if now - v[0] > 900]: IDEM.pop(k, None)
    key = (bk, req.path, rid) if rid else None
    if key and key in IDEM:   # xuddi shu so'rov takrorlandi: yangidan bajarmaymiz, birinchi natijani qaytaramiz
        ent = IDEM[key]
        if ent[1] is None: return web.json_response({"error": "busy"}, status=409)
        return web.Response(text=ent[1], status=ent[2], content_type="application/json")
    if bk in BUSY: return web.json_response({"error": "busy"}, status=409)   # bitta mijozdan bir vaqtda faqat bitta buyurtma/to'lov
    BUSY.add(bk)
    if key: IDEM[key] = [now, None, 0]
    try:
        resp = await handler(req)
        ok = False
        try: ok = bool(isinstance(resp, web.Response) and resp.status == 200 and json.loads(resp.text).get("ok"))
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
        if key:
            if ok: IDEM[key] = [now, resp.text, resp.status]
            else: IDEM.pop(key, None)   # xato bo'lsa qayta urinish mumkin
        return resp
    except BaseException:
        if key: IDEM.pop(key, None)
        raise
    finally: BUSY.discard(bk)
def req_tenant(req):
    """So'rov qaysi mijozga tegishli: X-Tenant sarlavhasi → ?tn= → (rasm so'rovlari uchun) Referer ichidagi ?tn=. Bo'lmasa 0 (platforma egasi)."""
    tn = req.headers.get("X-Tenant") or req.query.get("tn") or ""
    if not tn:
        try: tn = urllib.parse.parse_qs(urllib.parse.urlparse(req.headers.get("Referer", "")).query).get("tn", [""])[0]
        except Exception: tn = ""
    tn = tn.strip()
    if not tn or tn == "0": return TN.OWNER
    return TN.get(int(tn)) if tn.isdigit() and len(tn) < 9 else None
@web.middleware
async def mw(req, handler):
    t = req_tenant(req)
    if t is None or t.status != "active": return web.json_response({"error": "tenant"}, status=404)
    tok = TN.CUR.set(t)
    try: return await _mw(req, handler)
    finally: TN.CUR.reset(tok)
async def _mw(req, handler):
    try:
        if req.method == "OPTIONS": r = web.Response()
        else:
            if req.path == "/api/catalog":   # ro'yxatdan o'tmagan ham ochadi, shuning uchun IP bo'yicha cheklanadi (bepul DoS yo'li bo'lmasin)
                ip = client_ip(req)
                if _rl(cat_hits, ip, 90): return web.json_response({"error": "rate"}, status=429, headers=cors())
            if req.path.startswith("/api/") and req.path != "/api/catalog" and not req.path.startswith("/api/auth/"):
                u = check_init(req.headers.get("X-Init", "")); web_s = False
                if not u and req.headers.get("X-Web") == "1":   # veb-sayt: cookie sessiyasi (CSRF: maxsus sarlavha)
                    u = WA.session_user(req.cookies.get("sid")); web_s = bool(u)
                if not u:
                    ip = client_ip(req)
                    if _rl(bad_auth, ip, 40): return web.json_response({"error": "rate"}, status=429, headers=cors())   # soxta initData bilan urinishlar
                    return web.json_response({"error": "auth"}, status=401, headers=cors())
                req["u"] = D.user(u["id"], u.get("first_name", "")); req["tg"] = u; req["web"] = web_s
                if u["id"] != C.ADMIN_ID:
                    if (u.get("username") or "") != (req["u"]["username"] or ""): D.q("UPDATE users SET username=? WHERE id=?", (u.get("username") or "", u["id"]))
                    if is_blocked(u["id"]): return web.json_response({"error": "blocked", "msg": blk_text(u["id"], True)}, status=403, headers=cors())
                if not web_s and not has_phone(u["id"]): return web.json_response({"error": "phone"}, status=403, headers=cors())
                # so'rovlar cheklovi (obuna tekshiruvidan oldin): umumiy 120/daq, buyurtma/to'lov 12/daq
                if u["id"] != C.ADMIN_ID and (_rl(hits, u["id"], 120) or (req.method == "POST" and _rl(whits, u["id"], 12))):
                    return web.json_response({"error": "rate"}, status=429, headers=cors())
                miss = [] if web_s else await sub_missing(u["id"])   # veb-foydalanuvchida Telegram obuna/telefon tekshiruvi yo'q
                if miss: return web.json_response({"error": "sub", "channels": [{"name": x["name"], "url": x["url"]} for x in miss]}, status=403, headers=cors())
            r = await (guarded(req, handler) if (req.method == "POST" and req.path in GUARD and "u" in req) else handler(req))
    except web.HTTPException: raise
    except Exception:
        logging.exception("api error: %s", req.path)
        return web.json_response({"error": "server"}, status=500, headers=cors())
    r.headers.update(cors()); return r
def cors():
    if not C.ORIGIN or C.ORIGIN == "*": return {}   # Mini App shu serverning o'zida, CORS kerak emas
    return {"Access-Control-Allow-Origin": C.ORIGIN, "Access-Control-Allow-Headers": "Content-Type,X-Init,X-Rid,X-Web,X-Tenant", "Access-Control-Allow-Methods": "GET,POST,OPTIONS"}
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' https://telegram.org; "
       "style-src 'self' 'unsafe-inline'; frame-src https://oauth.telegram.org; "
       "img-src 'self' data: blob: https:; connect-src 'self'; media-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'none'; "
       "frame-ancestors https://web.telegram.org https://*.telegram.org https://t.me")
async def _sec(req, resp):
    h = resp.headers
    h["X-Content-Type-Options"] = "nosniff"; h["Referrer-Policy"] = "strict-origin-when-cross-origin"
    h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    h["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=(), payment=()"
    h["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"   # Telegram kirish oynasi (popup) uchun
    if req.path == "/" or req.path.endswith(".html"): h["Content-Security-Policy"] = CSP
    if "Cache-Control" not in h and (req.path == "/" or req.path.endswith((".html", ".js", ".css"))): h["Cache-Control"] = "no-cache"   # brauzer eski app.js/auth.js ni ushlab qolmasin (har safar yangilikni tekshiradi)
    if req.path.startswith("/api/"): h["Cache-Control"] = "no-store"   # balans va shaxsiy ma'lumotlar keshda qolmasin
    # Matn/JSON javoblarni gzip bilan siqish (trafik 5-10 marta kam, mobil tarmoqda tezroq)
    if (type(resp) is web.Response and resp.status == 200 and "Content-Encoding" not in h and isinstance(resp.body, (bytes, bytearray)) and len(resp.body) > 700
            and ((resp.content_type or "").startswith("text/") or resp.content_type in ("application/json", "application/javascript"))):
        try: resp.enable_compression()
        except Exception: pass

_CAT_CACHE = {}   # mijoz ID -> {"t":..., "v":...}
async def catalog(r):
    cc = _CAT_CACHE.setdefault(TN.current().id, {"t": 0, "v": None})
    if time.time() - cc["t"] > 3:   # 3 soniya kesh: ro'yxatdan o'tmagan oqim bazani va Telegram API'ni har safar urmasin
        cc["v"] = {**C.CATALOG, "games": public_catalog(), "bot": (await bot.me()).username, "rate": C.RATE, "promo": ({"pct": getattr(C, "PROMO_PCT", 50), "end": promo_end_ms()} if (promo_on() and not TN.current().id) else None), "tmin": getattr(C, "TOPUP_MIN", 5.0), "tmax": getattr(C, "TOPUP_MAX", 5000.0), "pay": [{k: x[k] for k in ("id", "name", "type", "cur", "color", "icon")} for x in C.PAY]}
        cc["t"] = time.time()
    return web.json_response(cc["v"])
async def notes_api(r):
    return web.json_response({"items": D.note_list(r["u"]["id"])})
async def notes_seen_api(r):
    try: last = int((await r.json()).get("last", 0))
    except Exception: return web.json_response({"error": "bad"}, status=400)
    D.note_seen(r["u"]["id"], last)
    return web.json_response({"ok": True})
async def me(r):
    u = r["u"]; n = D.q("SELECT COUNT(*) c FROM users WHERE invited_by=?", (u["id"],)).fetchone()["c"]
    b = D.q("SELECT COUNT(*) c FROM users WHERE invited_by=? AND paid=1", (u["id"],)).fetchone()["c"]
    return web.json_response({"balance": round(u["balance"], 2), "spent": round(u["spent"], 2), "lang": u["lang"], "ref": u["ref"], "refs": n, "reward": reward_info(u["id"]), "buyers": b, "bonus": round(u["bonus"], 2), "rating": rstats(), "admin": u["id"] == C.ADMIN_ID, "tenant": TN.current().id, "wallet": (diavex_balance(u["id"]) if (TN.current().id and u["id"] == C.ADMIN_ID) else None),
                              "sup_unread": D.tk_unread_admin() if u["id"] == C.ADMIN_ID else D.tk_unread_user(u["id"]), "notif_unread": D.note_unread(u["id"]),
                              "web": bool(r.get("web")), "name": u["name"] or "", "email": WA.email_of(u["id"]) if r.get("web") else ""})
def reward_item(fg):
    """Sovg'a mahsuloti: avval REWARD_ITEM id bo'yicha; /dxsync dan keyin id o'zgargan bo'lsa — nomida REWARD_MATCH (110) bor mahsulot
    (REWARD_REGION afzal, bo'lmasa eng arzoni)."""
    if not fg or fg.get("stars"): return None
    items = [i for its in fg.get("tabs", {}).values() for i in its]
    it = next((i for i in items if i["id"] == C.REWARD_ITEM), None)
    if it: return it
    if not C.REWARD_MATCH: return None
    rx = re.compile(r"(?<!\d)" + re.escape(C.REWARD_MATCH) + r"(?!\d)")
    cand = [i for i in items if rx.search(str(i.get("name") or ""))]
    if not cand: return None
    return min(cand, key=lambda i: ((i.get("region") or "").upper() != C.REWARD_REGION, i.get("price") or 0))
def reward_info(uid):
    """Do'stlar aksiyasi holati (Mini App uchun). Mahsulot katalogda bo'lmasa aksiya yashiriladi."""
    if not C.REWARD_ON or TN.current().id: return None
    try:
        fg = next((x for x in final_catalog() if x["id"] == C.REWARD_GAME), None)
        it = reward_item(fg)
        if not it: return None
        st = D.reward_status(uid, C.REWARD_NEED, C.REWARD_NEED_PAID, C.REWARD_REPEAT)
        return {**st, "need": C.REWARD_NEED, "game": C.REWARD_GAME, "item": it["id"], "name": it["name"], "need_paid": bool(C.REWARD_NEED_PAID)}
    except Exception:
        logging.exception("reward_info"); return None
def _saved_payload(uid, gid=None):
    """7 kunlik ID lar + har biriga nima olinganligi."""
    names = {g["id"]: g["name"] for g in final_catalog()}
    out = []
    for x in D.saved_ids(uid, gid):
        gname = names.get(x["game_id"], "")
        if not gname: continue   # katalogdan olib tashlangan o'yin
        try: f = json.loads(x["fields"] or "{}")
        except Exception: f = {}
        if not isinstance(f, dict) or not f: f = {"player_id": x["pid"]}
        agg = {}
        for b in D.id_buys(uid, gname, x["pid"]):
            n = b["item"] or b["title"] or "?"; agg[n] = agg.get(n, 0) + 1
        out.append({"game": x["game_id"], "game_name": gname, "pid": x["pid"], "fields": f, "region": x["region"] or "", "nick": x["nick"] or "",
                    "ts": int(x["ts"] or 0), "buys": [{"n": n, "c": c} for n, c in list(agg.items())[:6]]})
    return out
async def saved_api(r):
    uid = r["u"]["id"]
    if r.query.get("all"): return web.json_response({"items": _saved_payload(uid)})
    return web.json_response({"items": _saved_payload(uid, str(r.query.get("game") or "")[:40])})
TK_STAT = lambda t: "closed" if t["closed"] else ("new" if t["u_unread"] else ("wait" if t["last_from"] == "u" else "open"))
def _tk_item(t, admin=False):
    d = {"id": t["id"], "status": TK_STAT(t), "last": (t["last"] or "")[:80], "ts": int(t["upd"] or 0), "unread": t["a_unread"] if admin else t["u_unread"]}
    if admin: d.update(uid=t["uid"], name=t["uname"] or "—", username=t["uusername"] or "")
    return d
def _tk_view(t, msgs, admin=False):
    d = {"id": t["id"], "status": TK_STAT(t), "closed": bool(t["closed"]), "msgs": [{"f": x["frm"], "t": x["text"], "ts": int(x["ts"] or 0), **({"v": x["id"]} if x["fid"] else {})} for x in msgs]}
    if admin: d.update(uid=t["uid"], name=t["uname"] or "—", username=t["uusername"] or "")
    return d
def _tk_id(r):
    try: return int(r.query.get("id") or 0)
    except ValueError: return 0
async def _tk_body(r):
    try: d = await r.json()
    except Exception: d = {}
    if not isinstance(d, dict): d = {}
    return d, str(d.get("text") or "").strip()[:D.SUP_MAX_LEN]
async def tk_list_api(r):
    uid = r["u"]["id"]
    return web.json_response({"items": [_tk_item(t) for t in D.tk_list_user(uid)], "unread": D.tk_unread_user(uid)})
async def tk_get_api(r):
    g = D.tk_get(_tk_id(r), r["u"]["id"])
    if not g: return web.json_response({"error": "bad"})
    return web.json_response(_tk_view(*g))
async def tk_new_api(r):
    uid = r["u"]["id"]; _, txt = await _tk_body(r)
    if not txt: return web.json_response({"error": "bad"})
    if _rl(TK_HITS, uid, 8): return web.json_response({"error": "rate"})
    tid = D.tk_new(uid, txt)
    if tid == -1: return web.json_response({"error": "limit"})
    await tk_notify_admin(tid, uid, r["u"]["name"], txt)
    return web.json_response({"ok": True, "id": tid})
async def tk_send_api(r):
    uid = r["u"]["id"]; d, txt = await _tk_body(r)
    try: tid = int(d.get("id") or 0)
    except (TypeError, ValueError): tid = 0
    if not txt or not tid: return web.json_response({"error": "bad"})
    if _rl(TK_HITS, uid, 8): return web.json_response({"error": "rate"})
    res = D.tk_add(tid, "u", txt, uid)
    if res == -1: return web.json_response({"error": "limit"})
    if not res: return web.json_response({"error": "bad"})
    await tk_notify_admin(tid, uid, r["u"]["name"], txt)
    return web.json_response({"ok": True, "id": tid})
async def adm_tk_list(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    return web.json_response({"items": [_tk_item(t, True) for t in D.tk_list_admin()], "unread": D.tk_unread_admin()})
async def adm_tk_get(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    g = D.tk_get(_tk_id(r))
    if not g: return web.json_response({"error": "bad"})
    return web.json_response(_tk_view(*g, admin=True))
async def adm_tk_reply(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    d, txt = await _tk_body(r)
    try: tid = int(d.get("id") or 0)
    except (TypeError, ValueError): tid = 0
    if not txt or not tid: return web.json_response({"error": "bad"})
    owner = D.tk_add(tid, "a", txt)
    if not owner or owner == -1: return web.json_response({"error": "bad"})
    await tk_notify_user(tid, owner, txt)
    return web.json_response({"ok": True, "id": tid})
async def adm_tk_close(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    d, _ = await _tk_body(r)
    try: tid = int(d.get("id") or 0)
    except (TypeError, ValueError): tid = 0
    return web.json_response({"ok": bool(D.tk_close(tid))})
VOICE_EXT = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a"}
VOICE_MAX = 2 * 1024 * 1024
async def tk_voice_send(r):
    """Ovozli xabar: tana = audio baytlari, ?id=murojaat (0 = yangi, faqat mijoz), ?sec=davomiyligi."""
    uid = r["u"]["id"]; admin = r.path.startswith("/api/admin/")
    if admin and not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: tid = int(r.query.get("id") or 0); sec = max(1, min(int(r.query.get("sec") or 1), 120))
    except ValueError: return web.json_response({"error": "bad"})
    mime = r.content_type.lower(); ext = VOICE_EXT.get(mime)
    if not ext or (admin and not tid) or (r.content_length or 0) > VOICE_MAX: return web.json_response({"error": "bad"})
    data = await r.read()
    if not data or len(data) > VOICE_MAX: return web.json_response({"error": "bad"})
    if not admin and _rl(TK_HITS, uid, 8): return web.json_response({"error": "rate"})
    txt = f"🎤 {sec // 60}:{sec % 60:02d}"
    if not tid:
        tid = D.tk_new(uid, txt)
        if tid == -1: return web.json_response({"error": "limit"})
        owner = uid
    else:
        owner = D.tk_add(tid, "a" if admin else "u", txt, None if admin else uid)
        if owner == -1: return web.json_response({"error": "limit"})
        if not owner: return web.json_response({"error": "bad"})
    mid = D.tk_last_id(tid)
    # Audio Telegramda saqlanadi (bazada faqat file_id). Bu xabarning o'zi bildirishnoma ham bo'ladi.
    chat = owner if admin and not WA.is_web(owner) else C.ADMIN_ID
    who = "" if admin else f" · {H.escape(r['u']['name'] or '—')} · <code>{uid}</code>"
    kb = tk_admin_kb(tid) if chat == C.ADMIN_ID else None
    try:
        m = await bot.send_document(chat, BufferedInputFile(data, f"voice-{tid}-{mid}.{ext}"),
                                    caption=f"💬 <b>#{tid}</b>{who}\n{txt}", parse_mode="HTML", reply_markup=kb)
        f = m.voice or m.audio or m.document or m.video
        D.tk_set_voice(mid, f.file_id)
    except Exception:
        logging.exception("voice send"); D.tk_drop_msg(tid, mid)
        return web.json_response({"error": "send"})
    if admin: app_note(owner, "sup", tid, 0, txt)
    return web.json_response({"ok": True, "id": tid})
async def tk_audio(r):
    try: mid = int(r.query.get("mid") or 0)
    except ValueError: mid = 0
    v = D.tk_voice(mid)
    if not v or (v["uid"] != r["u"]["id"] and not _admin(r)): return web.Response(status=404)
    try: data = (await bot.download(v["fid"])).read()
    except Exception:
        logging.exception("voice download"); return web.Response(status=502)
    return web.Response(body=data, content_type="application/octet-stream")
async def saved_del(r):
    d = await r.json()
    D.del_saved(r["u"]["id"], str(d.get("game") or "")[:40], str(d.get("pid") or "")[:80])
    return web.json_response({"ok": True})
async def lang(r):
    l = (await r.json()).get("lang")
    if l in ("ru", "uz", "tg", "en"): D.q("UPDATE users SET lang=?, lang_set=1 WHERE id=?", (l, r["u"]["id"]))
    return web.json_response({"ok": True})
CHK = {}; chk_hits = {}
CHK_TTL = 30   # nik keshi (soniya): faqat ketma-ket bosishlar uchun, o'yinda nik almashsa darrov yangisi chiqsin
def _jpath(d, p):
    for k in p.split("."):
        d = d[int(k)] if isinstance(d, list) else d.get(k)
        if d is None: return None
    return d
def _fetch(url, headers):
    req = urllib.request.Request(url, headers={"User-Agent": "diavex-bot", "Accept": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=6) as r: return r.status, r.read(200_000).decode("utf-8", "replace")
async def check_id(game, pid, region=""):
    """('ok', nik) = topildi | ('noid', '') = bunday ID yo'q | ('unv', '') = tekshirib bo'lmadi (API yo'q yoki xato)."""
    if DX.enabled() and DXSTATE["on"]:
        gg = next((x for x in C.CATALOG["games"] if x["id"] == game), None)
        sku = (dx_sku_any(gg, region) or await dx_discover(gg, region)) if gg else None
        if sku:
            key = (game, pid, region); now = time.time(); c = CHK.get(key)
            if c and now - c[0] < CHK_TTL: return c[1], c[2]
            res = await DX.account_check(sku, pid)
            logging.warning("idcheck %s id=%s manba=%s sku=%s javob=%s nik=%r", game, pid, "almaz" if str(sku).startswith("az:") else "donatix", sku, *res)
            if res[0] != "unv":
                if len(CHK) > 2000: CHK.clear()
                CHK[key] = (now, *res)
            return res
    if not C.IDCHECK_URL: return "unv", ""
    key = (game, pid, region); now = time.time(); c = CHK.get(key)
    if c and now - c[0] < CHK_TTL: return c[1], c[2]
    q = urllib.parse.quote
    url = C.IDCHECK_URL.replace("{game}", q(str(C.IDCHECK_GAMES.get(game, game)))).replace("{id}", q(pid)).replace("{region}", q(region or ""))
    try:
        st, body = await asyncio.to_thread(_fetch, url, C.IDCHECK_HEADERS)
        nick = _jpath(_json.loads(body), C.IDCHECK_NICK)
        res = ("ok", str(nick)[:40]) if nick else ("unv", "")
    except urllib.error.HTTPError as e:
        res = ("noid", "") if e.code == 404 else ("unv", "")
    except Exception:
        logging.exception("idcheck failed"); res = ("unv", "")
    logging.warning("idcheck %s id=%s manba=IDCHECK_URL javob=%s nik=%r", game, pid, *res)
    if res[0] != "unv":
        if len(CHK) > 2000: CHK.clear()
        CHK[key] = (now, *res)
    return res
async def checkid(r):
    q = r.query; gid = q.get("game"); region = str(q.get("region") or "")
    try: raw = json.loads(q.get("fields") or "null")
    except Exception: raw = None
    if raw is None and q.get("id"): raw = {"player_id": q.get("id")}
    if _rl(chk_hits, r["u"]["id"], 10): return web.json_response({"error": "rate"}, status=429)
    gm = next((x for x in all_games() if x["id"] == gid), None)
    if gm and owner(D.dxcat_items)(gid):   # Donatix'dan olingan o'yin (katalog har doim platforma egasining bazasida)
        row = owner(D.dxcat_any)(gid, region)
        if not row: return web.json_response({"error": "bad"})
        if gm["kind"].startswith("telegram"): return web.json_response({"ok": True, "nick": None})
        keys = [f.get("key") for f in json.loads(row["fields"] or "[]") if f.get("key")] or ["player_id"]
        fields = parse_fields(raw, keys)
        if not fields: return web.json_response({"error": "bad"})
        st, nick = await dx_check_fields(gid, row["product_id"], fields)
        if st == "noid": return web.json_response({"error": "noid"})
        if nick: D.update_saved_nick(r["u"]["id"], gid, " / ".join(fields.values()), nick)   # saqlangan pid ham shu ko'rinishda
        return web.json_response({"ok": True, "nick": nick or None})
    g = next((x for x in C.CATALOG["games"] if x["id"] == gid), None)
    pid = str((raw or {}).get("player_id", "")).strip()
    if not g or not (pid.isdigit() and 5 <= len(pid) <= 14): return web.json_response({"error": "bad"})
    region = region if g.get("regions") and region in g["regions"] else ""
    st, nick = await check_id(g["id"], pid, region)
    if st == "noid": return web.json_response({"error": "noid"})
    if nick: D.update_saved_nick(r["u"]["id"], g["id"], pid, nick)
    return web.json_response({"ok": True, "nick": nick or None})

def now_s(): return datetime.now(timezone(timedelta(hours=C.TZ_HOURS))).strftime("%d.%m.%Y %H:%M")
def to_local(ts):
    try: return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=C.TZ_HOURS))).strftime("%d.%m.%Y %H:%M")
    except Exception: return str(ts or "—")
def order_caption(oid, game, product, pid, price, uid, full, un, when, nick=""):
    e = H.escape
    return (f"🛒 <b>Buyurtma #{oid}</b>\n🎮 O'yin: <b>{e(game)}</b>\n📦 Mahsulot: <b>{e(product)}</b>\n🆔 O'yinchi ID: <code>{e(str(pid))}</code>\n🎭 Nik: {("<b>" + e(nick) + "</b>") if nick else "⚠ tasdiqlanmagan"}\n💰 Summa: <b>{price:g} TJS</b>\n"
            f"👤 Ism: {e(full)}\n🔗 Username: {e(un)}\n🆔 ID: <code>{D.cid(uid)}</code>\n✈️ Telegram ID: <code>{uid}</code>\n🕒 Vaqt: {when}")
def order_kb(oid, postpone=False):
    rows = [[InlineKeyboardButton(text="✅ Bajarildi", callback_data=f"od{oid}"), InlineKeyboardButton(text="❌ Rad etish", callback_data=f"or{oid}")]]
    if postpone: rows.append([InlineKeyboardButton(text="⏳ Keyinga qoldirish", callback_data=f"ow{oid}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
WALLET_LOW = float(os.getenv("WALLET_LOW", "50") or 50); WALLET_WARN = {}
DXSTATE = {"on": True}; DX_RETRY = (5, 15); TASKS = set(); DX_WARNED = set()
TEMP_CODES = {"server_error", "rate_limited", "not_available", "temporarily_unavailable", "supplier_unavailable"}
@owner
def dx_resolve(item_id, region):
    """Mahsulot Donatix'ga bog'langan va avto yoqilgan bo'lsa product_id, aks holda None (qo'lda)."""
    if not (DX.enabled() and DXSTATE["on"]): return None
    return D.dx_get(item_id, region or "") or D.dx_get(item_id, "")
@owner
def dx_sku_any(g, region):
    for items in g["tabs"].values():
        for it in items:
            s = D.dx_get(it["id"], region or "") or D.dx_get(it["id"], "")
            if s: return s
    return None
DISC = {}
async def dx_discover(g, region):
    """Bog'lash qilinmagan bo'lsa ham ID tekshirish ishlashi uchun: Donatix'dan shu o'yin (va region) uchun bitta mahsulotni o'zi topadi."""
    if not (DX.enabled() and DXSTATE["on"]): return None
    key = (g["id"], region or ""); c = DISC.get(key)
    if c and time.time() - c[0] < (3600 if c[1] else 300): return c[1]
    prods = [p for p in await DX.products(q=C.DX_QUERIES.get(g["id"], g["name"]), pages=1, limit=100) if p.get("product_id")]
    nz = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower())
    keys = [k for k in (nz(g["name"]), nz(C.DX_CATEGORIES.get(g["id"], ""))) if k]
    qk = nz(C.DX_QUERIES.get(g["id"], ""))
    # faqat shu o'yinga tegishli mahsulotlar (boshqa o'yinniki bilan adashmaslik uchun)
    mine = [p for p in prods if any(nz(p.get("category_id")).startswith(k) for k in keys) or (qk and nz(p.get("category_name")) == qk)]
    rg = (region or "").upper()
    pick = (next((p for p in mine if str(p.get("region") or "").upper() == rg and rg), None)
            or next((p for p in mine if str(p.get("region") or "").upper() in ("", "GLOBAL")), None)
            or (mine[0] if mine else None))
    sku = pick["product_id"] if pick else None
    DISC[key] = (time.time(), sku)
    return sku
async def admin_say(text, kb=None):
    try: await bot.send_message(C.ADMIN_ID, text, parse_mode="HTML", reply_markup=kb)
    except Exception: logging.exception("admin_say failed")
def order_row_caption(oid):
    o = D.q("SELECT o.*, u.name uname FROM orders o JOIN users u ON u.id=o.uid WHERE o.id=?", (oid,)).fetchone()
    if not o: return None, None
    prod = (o["title"] or "")[len(o["game"] or ""):].strip() or (o["item"] or "")
    return o, order_caption(o["id"], o["game"] or "", prod, o["pid"], o["price"], o["uid"], o["uname"] or "—", "—", to_local(o["ts"]), o["nick"] or "")
async def dx_manual(oid, reason):
    """Avto bo'lmadi: buyurtma 'pending' qoladi, admin qo'lda bajaradi yoki rad etadi."""
    o, cap = order_row_caption(oid)
    if TN.current().id and o and o["status"] == "pending":   # mijoz boti: tannarx sizda, qo'lda bajarib bo'lmaydi
        tid, uname = TN.current().id, TN.current().bot_username
        if D.cancel_order(oid):
            await tell(o["uid"], "ordrej", no=oid, amt=f"{o['price']:.2f}")
            await admin_say(f"❌ Buyurtma #{oid} avto yetkazilmadi. Pul mijozga qaytarildi, ulgurji balans ham qaytdi.")
            async with TN.use(TN.OWNER): await admin_say(f"⚠️ Mijoz #{tid} (@{H.escape(uname)}) buyurtma #{oid} avto yuborilmadi: {H.escape(str(reason))[:300]}")
        return
    if o and o["status"] == "pending":
        await admin_say(cap + f"\n\n⚠ <b>Avto yuborilmadi:</b> {H.escape(str(reason))}\n👉 Qo'lda bajaring yoki rad eting.", order_kb(oid, postpone="insufficient" in str(reason).lower()))
CH_T = {
 "tg": dict(head="✅ <b>Фармоиш иҷро шуд!</b>", game="🎮 Бозӣ", prod="📦 Маҳсулот", pid="🆔 ID бозингар", nick="🎭 Никнейм", amt="💰 Маблағ", cur="TJS", order="🏷 Фармоиш", user="👤 Корбар"),
 "ru": dict(head="✅ <b>Заказ выполнен!</b>", game="🎮 Игра", prod="📦 Товар", pid="🆔 ID игрока", nick="🎭 Никнейм", amt="💰 Сумма", cur="TJS", order="🏷 Заказ", user="👤 Пользователь"),
 "uz": dict(head="✅ <b>Buyurtma bajarildi!</b>", game="🎮 O'yin", prod="📦 Mahsulot", pid="🆔 O'yinchi ID", nick="🎭 Nik", amt="💰 Summa", cur="TJS", order="🏷 Buyurtma", user="👤 Foydalanuvchi"),
 "en": dict(head="✅ <b>Order completed!</b>", game="🎮 Game", prod="📦 Product", pid="🆔 Player ID", nick="🎭 Nickname", amt="💰 Amount", cur="TJS", order="🏷 Order", user="👤 User"),
}
def _mask(s, keep=3):
    s = str(s or ""); return s if len(s) <= keep * 2 else s[:keep] + "•" * (len(s) - keep * 2) + s[-keep:]
CH_WARN = {"t": 0.0}
def ch_target():
    v = C.ORDERS_CHANNEL
    return int(v) if re.fullmatch(r"-?\d+", v or "") else v
def ch_text(o, uname, uname_tg=""):
    """Kanalga yuboriladigan 'chek' matni: to'liq ID, ism, @username va oxirida Telegram ID; tepada va pastda chiziq."""
    t = CH_T.get(C.CH_LANG, CH_T["tg"]); e = H.escape
    pid = str(o["pid"] or ""); LINE = "━━━━━━━━━━━━━━━━━━"
    who = f"{e(str(uname or '—')[:30])}" + (f" (@{e(uname_tg)})" if uname_tg else "") + f" ({D.cid(o['uid'])})"
    L = [t["head"], LINE,
         f"{t['game']}: <b>{e(o['game'] or '')}</b>", f"{t['prod']}: <b>{e(o['item'] or o['title'] or '')}</b>",
         f"{t['pid']}: {e(pid)}"]
    if o["nick"]: L.append(f"{t['nick']}: <b>{e(o['nick'])}</b>")
    L += [f"{t['amt']}: <b>{o['price']:.2f} {t['cur']}</b>", f"{t['order']}: <b>#{o['id']}</b>", f"{t['user']}: {who}", LINE]
    return "\n".join(L)
async def post_channel(oid):
    """Bajarilgan buyurtmani kanalga yuboradi (kanal sozlanmagan bo'lsa hech narsa qilmaydi)."""
    if not C.ORDERS_CHANNEL: return
    try:
        o = D.q("SELECT o.*, u.name uname FROM orders o JOIN users u ON u.id=o.uid WHERE o.id=?", (oid,)).fetchone()
        if not o: return
        un = ""; nm = o["uname"]
        try:
            ch = await bot.get_chat(o["uid"]); un = ch.username or ""; nm = ch.full_name or nm
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)   # foydalanuvchi ma'lumotini olib bo'lmasa, bazadagi ismi bilan yuboriladi
        kb = None
        try:   # kanalda web_app tugmasi ishlamaydi, shuning uchun botga oddiy havola
            me_ = await bot.me()
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=OPEN_BOT, url=f"https://t.me/{me_.username}")]])
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
        await bot.send_message(ch_target(), ch_text(o, nm, un), parse_mode="HTML", disable_notification=True, reply_markup=kb)
    except Exception as e:
        logging.exception("kanalga yuborib bo'lmadi")
        if time.time() - CH_WARN["t"] > 3600:   # adminga soatiga bir marta xabar beramiz
            CH_WARN["t"] = time.time()
            await admin_say(f"⚠ Buyurtma #{oid} kanalga yuborilmadi: {H.escape(str(e))[:200]}\nBot kanalda admin va «xabar yuborish» huquqiga egami? ORDERS_CHANNEL to'g'rimi?")
@dp.message(Command("chtest"))
async def ch_test(m: Message):
    if m.from_user.id != C.ADMIN_ID: return
    if not C.ORDERS_CHANNEL: return await m.answer("ORDERS_CHANNEL yozilmagan (Render → Environment).")
    try:
        await bot.send_message(ch_target(), "✅ Test: kanal ulandi. Bajarilgan buyurtmalar shu yerga tushadi.", disable_notification=True)
        await m.answer("✅ Kanalga yuborildi. Ulanish to'g'ri.")
    except Exception as e: await m.answer(f"❌ Kanalga yuborib bo'lmadi: {H.escape(str(e))[:300]}\nBotni kanalga admin qiling (xabar yuborish huquqi bilan) va ORDERS_CHANNEL ni tekshiring.", parse_mode="HTML")

async def dx_done(oid):
    if D.order_finish(oid):
        o = D.q("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        if not o["src_tid"]: await notify(o["uid"], "done", o); await post_channel(o["id"])   # mijoz buyurtmasi: kartani xaridor oladi, kanalga chiqmaydi
        await admin_say(f"✅ Buyurtma #{oid} Donatix orqali avto bajarildi.")
async def dx_fail(oid, why):
    o = D.cancel_order(oid)   # pul mijozga qaytadi
    if o:
        if not o["src_tid"]: await tell(o["uid"], "ordrej", no=oid, amt=f"{o['price']:.2f}")
        await admin_say(f"❌ Buyurtma #{oid} bajarilmadi: {H.escape(str(why))}\n💰 Pul mijozga qaytarildi.")
@owner
def cfg_rate():
    try:
        v = D.set_get("usd_tjs"); return float(v) if v not in (None, "") else C.USD_TJS
    except Exception: return C.USD_TJS
@owner
def cfg_markup_base():
    try:
        v = D.set_get("markup"); return float(v) / 100.0 if v not in (None, "") else C.DX_MARKUP
    except Exception: return C.DX_MARKUP
def promo_end_ms():
    try:
        import datetime as _dt
        return int(_dt.datetime.fromisoformat(getattr(C, "PROMO_END", "")).timestamp() * 1000)
    except Exception: return 0
def promo_on(): return promo_end_ms() > time.time() * 1000
def cfg_markup():
    """Aksiya vaqtida ustama PROMO_MARKUP% (faqat asosiy do'kon), aks holda admin belgilagan ustama."""
    try:
        if promo_on() and not TN.current().id: return float(getattr(C, "PROMO_MARKUP", 1.0)) / 100.0
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    return cfg_markup_base()
def _final_owner(include_hidden=False):
    """Mini App ko'radigan katalog = Donatix/catalog.json + admin o'zgartirishlari (narx, nom, yashirish, qo'shilgan mahsulot va region)."""
    ov = {r["item_id"]: r for r in D.ov_all()}; cust = D.cust_all(); regs = D.reg_all(); gh = D.ghide_all(); out = []
    tmv = D.tabmv_all(); tren = D.tabren_all()
    for g0 in dx_catalog():
        g = json.loads(json.dumps(g0)); gid = g["id"]; dyn = "kind" in g
        g["hidden"] = gid in gh; g["dx"] = dyn   # dx: Donatix orqali avto bajariladi (AUTO belgisi)
        if g["hidden"] and not include_hidden: continue
        hr = {r["region"] for r in regs if r["game_id"] == gid and r["hidden"]}
        if g.get("stars"):
            o = ov.get(g["stars"]["id"]); g["stars"]["auto"] = g["stars"]["unit"]
            if o and o["price"] is not None: g["stars"]["unit"] = o["price"]
            g["stars"]["hidden"] = bool(o and o["hidden"])
            if g["stars"]["hidden"] and not include_hidden: continue
        for tab in list(g["tabs"]):
            keep = []
            for it in g["tabs"][tab]:
                o = ov.get(it["id"]); it.update(src="dx" if dyn else "static", auto=it["price"], hidden=False, ov=False)
                if o:
                    if o["name"]: it["name"] = o["name"]
                    if o["price"] is not None: it["price"] = o["price"]; it["ov"] = True
                    it["hidden"] = bool(o["hidden"])
                if it.get("region") in hr: it["hidden"] = True
                if it["hidden"] and not include_hidden: continue
                keep.append(it)
            g["tabs"][tab] = keep
        for c in cust:
            if c["game_id"] != gid: continue
            it = {"id": f"c{c['id']}", "name": c["name"], "price": c["price"], "region": c["region"] or "", "src": "cust", "sku": c["sku"] or "", "auto": None, "ov": False,
                  "hidden": bool(c["hidden"]) or (c["region"] in hr)}
            if it["hidden"] and not include_hidden: continue
            g["tabs"].setdefault(c["tab"] or "📦", []).append(it)
        if not g.get("stars"):   # bo'lim nomlari va mahsulotni boshqa bo'limga ko'chirish (admin)
            rn = {r["old"]: r["new"] for r in tren if r["game_id"] == gid}; nt = {}; g["tabmap"] = {}
            for t0 in g["tabs"]: nt.setdefault(rn.get(t0, t0), []); g["tabmap"][t0] = rn.get(t0, t0)
            for t0, its in g["tabs"].items():
                for it in its:
                    it["tab0"] = rn.get(t0, t0); nt.setdefault(tmv.get(it["id"]) or it["tab0"], []).append(it)
            g["tabs"] = nt
        rl = list(g.get("regions") or []); tt = dict(g.get("region_titles") or {})
        for r_ in regs:
            if r_["game_id"] == gid:
                if r_["region"] not in rl: rl.append(r_["region"])
                if r_["title"]: tt[r_["region"]] = r_["title"]
        for items in g["tabs"].values():
            for it in items:
                if it.get("region") and it["region"] not in rl: rl.append(it["region"])
        if not include_hidden: rl = [x for x in rl if x not in hr]
        if rl: g["regions"] = rl; g["region_titles"] = tt
        g["hidden_regions"] = sorted(hr)
        if not include_hidden: g["tabs"] = {k: v for k, v in g["tabs"].items() if v} or ({"⭐": []} if g.get("stars") else {})
        out.append(g)
    return out
def _up(x, nd=2): return math.ceil(x * 10 ** nd - 1e-9) / 10 ** nd
def tn_margin(): return float(TN.pcfg_get("tn_margin", "10") or 10) / 100.0   # mijoz narx qo'ymagan mahsulotlarga standart ustama
def final_catalog(include_hidden=False):
    """Joriy mijoz uchun katalog. Platforma egasi: o'zining katalogi. Mijoz: egasining katalogi (= ulgurji narx) + mijozning o'z sotuv narxi (kamida ulgurji)."""
    t = TN.current()
    if t.id == 0: return _final_owner(include_hidden)
    with TN.use(TN.OWNER): base = _final_owner(False)   # egasi yashirgan narsa mijozga ham ko'rinmaydi
    extra = float((t.row["markup"] if t.row is not None and t.row["markup"] is not None else 0) or 0) / 100.0
    mg = tn_margin(); ov = {r["item_id"]: r for r in D.ov_all()}   # mijoz bazasidagi narx o'zgartirishlari
    def sale(iid, w, nd):
        o = ov.get(iid); mine = o["price"] if o and o["price"] is not None else None
        return (max(mine, w) if mine is not None else max(w, _up(w * (1 + mg), 1 if nd == 2 else 4))), mine is not None
    auto_on = DX.enabled() and DXSTATE["on"]
    def auto_ok(g, it):   # mijoz faqat avto yetkaziladigan mahsulotni sota oladi (qo'lda bajariladiganlar sizning botingizda qoladi)
        if not auto_on: return False
        if it["src"] == "dx": return True
        if it["src"] == "cust": return bool(it.get("sku"))
        return any(dx_resolve(it["id"], r) for r in (list(g.get("regions") or []) + [""]))
    keep = []
    for g in base:
        for tab in list(g["tabs"]):
            g["tabs"][tab] = [it for it in g["tabs"][tab] if auto_ok(g, it)]
            if not g["tabs"][tab]: del g["tabs"][tab]
        if g.get("stars") and not auto_on: g["stars"] = None
        if g["tabs"] or g.get("stars"): keep.append(g)
    base = keep
    for g in base:
        g["hidden"] = False; g["hidden_regions"] = []
        if g.get("stars"):
            s = g["stars"]; w = _up(s["unit"] * (1 + extra), 4); s["auto"] = w; s["unit"], s["ov"] = sale(s["id"], w, 4); s["hidden"] = False
        for items in g["tabs"].values():
            for it in items:
                w = _up(it["price"] * (1 + extra)); it["wholesale"] = w; it["auto"] = w
                it["price"], it["ov"] = sale(it["id"], w, 2); it["hidden"] = False
    return base
@owner
def info_list(gid): return [{"img": (f"/gi/{gid}/{b['pos']}?v={b['ver']}" if b["has"] else ""), "txt": b["txt"] or ""} for b in D.info_get(gid)]
def local_icon(gid, name=""):
    """Repodagi ikonka fayli: <id>.png yoki <o'yin nomi>.png (/ico/ uchun)."""
    nz = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
    want = {nz(gid), nz(gid[2:] if gid.startswith("g_") else gid), nz(name)} - {""}
    return next((os.path.join(HERE, f) for f in os.listdir(HERE) if f.lower().endswith(".png") and nz(f[:-4]) in want), None)
def has_icon(g):
    gid = g["id"]
    if not gid.startswith("g_"):   # app.js bu o'yinlar uchun /<id>.webp so'raydi (bo'lmasa .png beriladi)
        return any(os.path.exists(os.path.join(HERE, gid + e)) for e in (".webp", ".png"))
    return bool(local_icon(gid, g["name"])) or str(owner(D.icon_get)(gid) or "").startswith("https://")
def public_catalog():
    gs = final_catalog()
    for g in gs:
        g["ico"] = has_icon(g)
        for k in ("hidden", "hidden_regions", "tabmap"): g.pop(k, None)
        if g.get("stars"): g["stars"].pop("auto", None); g["stars"].pop("hidden", None); g["stars"].pop("ov", None)
        if g.get("infoblocks"): g["info"] = info_list(g["id"])
        for items in g["tabs"].values():
            for it in items:
                for k in ("src", "auto", "ov", "hidden", "sku", "tab0", "wholesale"): it.pop(k, None)
    return gs
def _admin(r): return r["u"]["id"] == C.ADMIN_ID
def admin_game_view(gid):
    fg = next((x for x in final_catalog(True) if x["id"] == gid), None)
    if not fg: return None
    items = []
    for tab, its in fg["tabs"].items():
        for it in its:
            items.append({"id": it["id"], "name": it["name"], "region": it.get("region") or "", "tab": tab, "price": it["price"], "auto": it.get("auto"), "ov": bool(it.get("ov")),
                          "hidden": bool(it.get("hidden")), "src": it["src"], "sku": it.get("sku", ""), "tab0": it.get("tab0", tab)})
    if fg.get("stars"):
        s = fg["stars"]; items.append({"id": s["id"], "name": "1 ⭐ (har bir star narxi)", "region": "", "tab": "⭐", "price": round(s["unit"], 4), "auto": round(s["auto"], 4),
                                       "ov": s["unit"] != s["auto"], "hidden": bool(s.get("hidden")), "src": "stars", "sku": ""})
    tt = fg.get("region_titles") or {}
    regions = [{"region": r_, "title": tt.get(r_, ""), "hidden": r_ in fg["hidden_regions"]} for r_ in (fg.get("regions") or [])]
    return {"id": fg["id"], "name": fg["name"], "icon": fg.get("icon", ""), "color": fg.get("color", "#334"), "hidden": fg["hidden"], "regions": regions, "items": items, "stars": bool(fg.get("stars")), "auto": bool(D.auto_get(gid)), "infoblocks": bool(fg.get("infoblocks")), "info": (info_list(gid) if fg.get("infoblocks") else []), "tabs": ([] if fg.get("stars") else list(fg["tabs"].keys()))}
async def admin_games(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: az_ids = {x[0] for x in D.q("SELECT DISTINCT game_id FROM dxcat WHERE product_id LIKE 'az:%' AND active=1").fetchall()}
    except Exception: az_ids = set()
    az_ids |= set(DX.az_static_ids())
    games = [{"id": g["id"], "name": g["name"], "icon": g.get("icon", ""), "color": g.get("color", "#334"), "hidden": g["hidden"], "src": "az" if (g["id"].startswith("g_az_") or g["id"] in az_ids) else "dx",
              "count": sum(len(v) for v in g["tabs"].values()) + (1 if g.get("stars") else 0)} for g in final_catalog(True)]
    return web.json_response({"ok": True, "games": games, "settings": ({"markup": 0, "usd_tjs": 0} if TN.current().id else {"markup": round(cfg_markup_base() * 100, 2), "usd_tjs": cfg_rate()}), "tenant": TN.current().id})
async def admin_game_api(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    g = admin_game_view(str(r.query.get("id", "")))
    return web.json_response({"ok": True, "game": g}) if g else web.json_response({"error": "bad"})
async def tn_admin_save(d):
    """Mijoz boti: faqat sotuv narxini o'zgartiradi (kamida ulgurji narx). Nom, yashirish, yangi mahsulot, region, rasm — yo'q."""
    gid = str(d.get("game") or ""); view = admin_game_view(gid)
    if not view: return web.json_response({"error": "bad"})
    known = {i["id"]: i for i in view["items"]}; edits = []
    for e in (d.get("edits") or [])[:500]:
        iid = str(e.get("id") or ""); it = known.get(iid)
        if not it: continue
        if e.get("reset"): edits.append((iid, None)); continue
        if "price" not in e: continue
        try: p = round(float(e["price"]), 4)
        except Exception: return web.json_response({"error": "bad", "msg": f"Narx noto'g'ri: {it['name']}"})
        w = float(it["auto"] or 0)
        if not (0 < p <= 100000) or p + 1e-9 < w: return web.json_response({"error": "bad", "msg": f"{it['name']}: narx ulgurji narxdan ({w:g}) past bo'lmasin"})
        edits.append((iid, p))
    D.tn_price_apply(edits)
    return web.json_response({"ok": True})
async def admin_save(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    d = await r.json(); gid = str(d.get("game") or "")
    if TN.current().id: return await tn_admin_save(d)
    if gid and d.get("del_game"):   # o'yinni o'chirish (Donatix'dan qo'shilgan bo'lsa butunlay, asosiy bo'lsa yashiriladi)
        if D.auto_get(gid): D.auto_ban(gid); return web.json_response({"ok": True, "deleted": True})
        D.admin_apply(gid, [], [], [], [], True, {}); return web.json_response({"ok": True, "deleted": False})
    def num(x, lo, hi):
        try: v = float(x)
        except Exception: return None
        return round(v, 4) if lo <= v <= hi else None
    settings = {}
    st = d.get("settings") or {}
    if st:
        mk, rt = num(st.get("markup"), 0, 300), num(st.get("usd_tjs"), 0.01, 1000)
        if mk is None or rt is None: return web.json_response({"error": "bad", "msg": "Ustama 0–300, kurs 0.01–1000 bo'lishi kerak"})
        settings = {"markup": mk, "usd_tjs": rt}
    edits, adds, dels, regions, hide, tabren = [], [], [], [], None, []
    if gid:
        view = admin_game_view(gid)
        if not view: return web.json_response({"error": "bad"})
        known = {i["id"]: i for i in view["items"]}
        for e in (d.get("edits") or [])[:500]:
            iid = str(e.get("id") or ""); it = known.get(iid)
            if not it: continue
            x = {"id": iid}
            if "name" in e:
                nm = str(e["name"] or "").strip()[:60]
                if it["src"] == "cust" and not nm: return web.json_response({"error": "bad", "msg": "Qo'lda qo'shilgan mahsulot nomi bo'sh bo'lmasin"})
                if it["src"] != "stars": x["name"] = nm or None
            if e.get("reset"): x["reset"] = True
            elif "price" in e:
                lo = 0.001 if it["src"] == "stars" else 0.1
                p = num(e["price"], lo, 100000)
                if p is None: return web.json_response({"error": "bad", "msg": f"Narx noto'g'ri: {it['name']}"})
                x["price"] = p
            if "hidden" in e: x["hidden"] = bool(e["hidden"])
            if "tab" in e and it["src"] != "stars":
                tb = str(e["tab"] or "").strip()[:24]
                if tb and tb != it["tab"]: x["tab"] = tb; x["tab0"] = it.get("tab0")
            edits.append(x)
        for a in (d.get("adds") or [])[:100]:
            nm = str(a.get("name") or "").strip()[:60]; p = num(a.get("price"), 0.1, 100000)
            rg = str(a.get("region") or "").strip()[:20]; tb = str(a.get("tab") or "📦").strip()[:20] or "📦"; sku = str(a.get("sku") or "").strip()[:60]
            if not nm or p is None or (rg and not re.fullmatch(r"[\w .\-]+", rg)): return web.json_response({"error": "bad", "msg": "Yangi mahsulot ma'lumoti noto'g'ri"})
            adds.append({"name": nm, "price": p, "region": rg, "tab": tb, "sku": sku, "hidden": int(bool(a.get("hidden")))})
        cust_ids = {int(i["id"][1:]) for i in view["items"] if i["src"] == "cust"}
        dels = [int(x) for x in (d.get("dels") or []) if str(x).isdigit() and int(x) in cust_ids]
        for rg in (d.get("regions") or [])[:50]:
            nm = str(rg.get("region") or "").strip()[:20]
            if not re.fullmatch(r"[\w .\-]+", nm): return web.json_response({"error": "bad", "msg": "Region nomi noto'g'ri"})
            regions.append({"region": nm, "title": str(rg.get("title") or "").strip()[:30], "hidden": int(bool(rg.get("hidden")))})
        fgv = next((x for x in final_catalog(True) if x["id"] == gid), None) or {}
        tmap = fgv.get("tabmap") or {}
        for tr in (d.get("tabren") or [])[:30]:
            fr = str(tr.get("from") or "").strip(); to = re.sub(r"[\x00-\x1f]", "", str(tr.get("to") or "")).strip()[:24]
            if not fr or fr == to: continue
            if not to: return web.json_response({"error": "bad", "msg": "Bo'lim nomi bo'sh bo'lmasin"})
            ids = [i["id"] for i in view["items"] if i["tab"] == fr and i["src"] not in ("cust", "stars")]
            tabren.append({"from": fr, "to": to, "origs": [t0 for t0, t1 in tmap.items() if t1 == fr], "ids": ids})
        if "hide_game" in d: hide = bool(d["hide_game"])
    D.admin_apply(gid, edits, adds, dels, regions, hide, settings, tabren)
    return web.json_response({"ok": True})
DX.RATE[0] = cfg_rate   # Almaz TJ narxlari (TJS) ichki hisobda USD ga o'tkaziladi
def dx_price_tjs(usd, qty=1):
    """Donatix narxi (USD) -> bizning narx (TJS): kurs va ustama (standart +30%) bilan, 0.1 ga yuqoriga yaxlitlanadi."""
    return max(0.1, math.ceil(float(usd) * qty * cfg_rate() * (1 + cfg_markup()) * 10 - 1e-9) / 10)
nz = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower())
def _qty(name):
    mm = re.search(r"\d+", str(name or "")); return int(mm.group()) if mm else 0
def dx_match(p, gm, cat, qq):
    keys = [k for k in (nz(cat), nz(gm["name"])) if k]
    return any(nz(p.get("category_id")).startswith(k) for k in keys) or bool(nz(qq) and nz(p.get("category_name")) == nz(qq))
REGION_KEYS = ("region", "region_code", "region_id", "region_name", "region_title", "country", "country_code", "server", "zone", "locale", "area")
def p_region(p):
    for k in REGION_KEYS:
        v = p.get(k)
        if v not in (None, "", []): return str(v)
    return ""
def tab_for(name, emo, kind):
    if kind == "telegram_stars": return "⭐"
    if kind.startswith("telegram"): return "💎"
    mm = re.match(r"\s*\d[\d\s.,]*\s*(.*)", str(name))
    if mm and re.match(r"\s*\d", str(name)):   # raqam bilan boshlansa: valyuta paketi (Diamonds, UC, ...)
        unit = re.sub(r"[^\w\s+.\-]", "", mm.group(1), flags=re.UNICODE).strip()[:14]
        return f"{emo or '💎'} {unit or 'Paketlar'}".strip()
    return "📑 Pass"
PALETTE = ["#2563eb", "#7c3aed", "#db2777", "#ea580c", "#0f766e", "#4f46e5", "#b45309", "#0e7490"]
@owner
def all_games():
    """config.py dagi o'yinlar + /dximport bilan Donatix'dan qo'shilganlar."""
    base = list(C.DX_GAMES); ids = {g["id"] for g in base}; out = []
    for a in D.auto_all():
        if a["game_id"] in ids: continue
        out.append({"id": a["game_id"], "name": a["name"], "sub": "", "icon": "🎮", "color": PALETTE[sum(map(ord, a["game_id"])) % len(PALETTE)], "kind": "topup", "cat": "", "q": "", "auto": True})
    return base + sorted(out, key=lambda g: g["name"].lower())
def dx_rows(gm, prods, kind="topup"):
    """Donatix mahsulotlari -> dxcat qatorlari (region aniqlash bilan). (rows, manba)"""
    regs = [p_region(p) for p in prods]; src = "region" if any(regs) else ""
    if not any(regs):
        cats = [str(p.get("category_id") or "") for p in prods]
        if len(set(cats)) > 1:
            pre = os.path.commonprefix(cats)
            regs = [(c[len(pre):].strip("_- ") or str(p.get("category_name") or "")).upper() for c, p in zip(cats, prods)]; src = "kategoriya"
    if not any(regs):
        nm = [re.search(r"[\(\[]([^\)\]]{2,20})[\)\]]\s*$", str(p.get("name") or "")) for p in prods]
        if sum(1 for x in nm if x) * 2 >= len(prods) and any(nm): regs = [x.group(1).upper() if x else "" for x in nm]; src = "nom"
    best = {}
    for p, rg in zip(prods, regs):
        try: usd = float(p.get("price_usd") or 0)
        except Exception: usd = 0
        if usd <= 0: continue
        name = str(p.get("name") or p.get("title") or p["product_id"]); emo = p.get("emoji") or ""
        shown = name if (not emo or emo in name) else f"{name} {emo}"
        title = str(p.get("region_title") or rg)
        row = (p["product_id"], gm["id"], rg, title, shown, tab_for(name, "" if str(p["product_id"]).startswith("az:") else emo, kind), emo, usd,
               json.dumps(p.get("fields") or [], ensure_ascii=False), kind, _qty(name), int(p.get("min_quantity") or 0), int(p.get("max_quantity") or 0))
        k = (rg, shown)
        if k not in best or usd < best[k][7]: best[k] = row
    return list(best.values()), src
async def dx_import(create=True):
    """Donatix'dagi BARCHA top-up o'yinlarni oladi (config.py dagilardan tashqari). create=False: faqat mavjudlarini yangilaydi."""
    import collections
    if not cfg_rate(): return {"_": "USD_TJS yozilmagan (Render → Environment)"}
    prods = await DX.products(kind="topup", pages=40)
    keys = DX.az_drop_keys()
    if keys:   # Almaz TJ egallagan o'yinlarning eski Donatix nusxalari yashiriladi (bir o'yin ikki marta chiqmasin)
        for a in D.auto_all():
            if a["game_id"].startswith("g_az_"): continue
            s = nz(a["name"]) + nz(a["cats"])
            if any(k in s for k in keys): D.auto_ban(a["game_id"])
    cfgs = []
    for gm in C.DX_GAMES:
        if gm["kind"].startswith("telegram"): continue
        cf = D.dxgame_get(gm["id"]); cfgs.append((gm, (cf["cat"] if cf else "") or gm.get("cat", "")))
    prods = [p for p in prods if p.get("product_id") and p.get("category_id") and not any(dx_match(p, gm, cat, "") for gm, cat in cfgs)]
    if not prods: return {"new": 0, "upd": 0, "rows": 0, "skip": 0}
    base = lambda c: re.sub(r"_(?:[a-z]{2,3}|global|cis|latam|mena|sea|row)$", "", c)
    cnt = collections.Counter(base(str(p["category_id"])) for p in {str(p["category_id"]): p for p in prods}.values())
    groups = {}
    for p in prods:
        c = str(p["category_id"]); groups.setdefault(base(c) if cnt[base(c)] > 1 else c, []).append(p)
    old = {a["game_id"]: a for a in D.auto_all(True)}; rep = {"new": 0, "upd": 0, "rows": 0, "skip": 0}
    for key, ps in groups.items():
        gid = "g_" + (re.sub(r"[^a-z0-9_]", "", key.lower())[:30] or hashlib.md5(key.encode()).hexdigest()[:8])
        if gid in old and old[gid]["banned"]: rep["skip"] += 1; continue
        if gid not in old and not create: continue
        names = [re.sub(r"\s*[\(\[][^\)\]]{1,25}[\)\]]\s*$", "", str(p.get("category_name") or "")).strip() for p in ps]
        cn = collections.Counter(n for n in names if n)
        name = cn.most_common(1)[0][0] if cn else key
        if len(cn) > 1:
            pre = os.path.commonprefix(list(cn)).strip(" -_(")
            if len(pre) >= 3: name = pre
        rows, _src = dx_rows({"id": gid}, ps)
        if not rows: continue
        D.auto_set(gid, name, sorted({str(p["category_id"]) for p in ps}))
        D.dxcat_replace(gid, rows)
        rep["upd" if gid in old else "new"] += 1; rep["rows"] += len(rows)
    try: await dx_icons()
    except Exception: logging.exception("dx_icons")
    return rep

# ---------- O'YIN IKONKALARI (Donatix'dan avtomatik) ----------
from urllib.parse import urljoin
ICO_DIR = "/tmp/diavex-icons"
def img_of(d, depth=0):
    """Donatix javobidagi (mahsulot/kategoriya) rasm havolasini topadi."""
    if not isinstance(d, dict): return ""
    base = C.ICON_BASE.rstrip("/") + "/"
    def url(v):
        if isinstance(v, dict): v = v.get("url") or v.get("src") or ""
        if not isinstance(v, str) or not v.strip() or v.startswith("data:"): return ""
        v = v.strip()
        return urljoin(base, v) if v.startswith(("http", "/")) else urljoin(base, "/" + v)
    names = ("image", "image_url", "img", "icon", "icon_url", "logo", "logo_url", "picture", "thumbnail", "thumb", "cover", "photo", "category_image", "category_icon", "category_logo", "game_image", "game_icon")
    for k in names:
        u = url(d.get(k))
        if u: return u
    for k, v in d.items():
        if re.search(r"img|image|icon|logo|pic|thumb|cover", str(k), re.I):
            u = url(v)
            if u: return u
    if depth < 1:
        for k in ("category", "game"):
            u = img_of(d.get(k), depth + 1)
            if u: return u
    return ""
async def dx_icons():
    """Donatix'dagi o'yinlar rasmlarini topib, har bir avto-o'yinga bog'laydi. (bog'landi, jami, namuna kalitlari)"""
    prods = await DX.products(kind="topup", pages=40); cats = await DX.categories()
    by = {}
    for c in cats:
        u = img_of(c); cid = str(c.get("category_id") or c.get("id") or "")
        if u and cid: by[cid] = u
    for p in prods:
        u = img_of(p); cid = str(p.get("category_id") or "")
        if u and cid and cid not in by: by[cid] = u
    ok = tot = 0
    for a in D.auto_all():
        tot += 1
        try: cl = json.loads(a["cats"] or "[]")
        except Exception: cl = []
        u = next((by[c] for c in cl if c in by), "")
        if not u and C.ICON_TPL and cl: u = C.ICON_TPL.replace("{cat}", str(cl[0])).replace("{game}", a["game_id"])
        if u: D.icon_set(a["game_id"], u); ok += 1
    sample = ""
    if not ok:
        npi = sum(1 for p in prods if p.get("image_url")); nci = sum(1 for c in cats if c.get("image_url"))
        sample = f"image_url bor: mahsulot {npi}/{len(prods)}, kategoriya {nci}/{len(cats)}"
        ex = [(p.get("category_id"), p.get("image_url")) for p in prods if p.get("image_url")][:3]
        sample += "\nrasmli namunalar: " + repr(ex)
        if cats: sample += "\nkategoriya: " + json.dumps({k: (v if k != "products" else "...") for k, v in cats[0].items()}, ensure_ascii=False)[:500]
        if prods:
            st, d = await DX.call("GET", "/products/" + urllib.parse.quote(str(prods[0]["product_id"])))
            sample += f"\nmahsulot HTTP {st}: " + json.dumps(d, ensure_ascii=False)[:700]
    return ok, tot, sample
import socket, ipaddress
def _public_https(url):
    """Faqat https va faqat ochiq (internet) manzillar: ichki tarmoq/localhost/metadata manzillariga so'rov yuborilmaydi (SSRF)."""
    pu = urllib.parse.urlparse(url)
    if pu.scheme != "https" or not pu.hostname: raise ValueError("faqat https")
    for ai in socket.getaddrinfo(pu.hostname, pu.port or 443, proto=socket.IPPROTO_TCP):
        ip = ipaddress.ip_address(ai[4][0])
        if not ip.is_global: raise ValueError("ichki manzil taqiqlangan")
class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _public_https(newurl); return super().redirect_request(req, fp, code, msg, headers, newurl)
ICO_OK = {"image/png", "image/jpeg", "image/webp", "image/gif"}   # svg va boshqalar taqiqlanadi (skript bo'lishi mumkin)
def _dl_icon(url, path):
    _public_https(url)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; DiavexBot/1.0)", "Accept": "image/*"})
    with urllib.request.build_opener(_SafeRedirect).open(req, timeout=15) as r:
        data = r.read(2_000_001); ct = r.headers.get("Content-Type", "image/png").split(";")[0].strip().lower()
    if len(data) > 2_000_000 or ct not in ICO_OK: raise ValueError("rasm emas")
    os.makedirs(ICO_DIR, exist_ok=True)
    open(path, "wb").write(data); open(path + ".ct", "w").write(ct)
async def ico(r):
    gid = re.sub(r"[^a-z0-9_]", "", r.match_info["g"].lower()); u = owner(D.icon_get)(gid)
    gm = next((x for x in all_games() if x["id"] == gid), None)
    loc = local_icon(gid, gm["name"] if gm else "")   # o'yin nomi.png yoki id.png
    if loc: return web.FileResponse(loc, headers={"Cache-Control": "public, max-age=3600"})
    path = os.path.join(ICO_DIR, gid)
    if not u or not u.startswith("https://"): return web.Response(status=404)
    if not os.path.exists(path):
        try: await asyncio.to_thread(_dl_icon, u, path)
        except Exception: logging.warning("icon %s: yuklab bo'lmadi", gid); return web.Response(status=404)
    ct = open(path + ".ct").read().strip() if os.path.exists(path + ".ct") else "image/png"
    if ct not in ICO_OK: return web.Response(status=404)
    return web.Response(body=open(path, "rb").read(), content_type=ct, headers={"Cache-Control": "public, max-age=604800", "Content-Security-Policy": "default-src 'none'; sandbox"})
@dp.message(Command("dxids"))
async def dx_ids(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID: return
    f = (command.args or "").strip().lower()
    rows = [f"<code>{H.escape(g['id'])}</code> — {H.escape(g['name'])}" for g in all_games() if not f or f in g["name"].lower() or f in g["id"]]
    if not rows: return await m.answer("Topilmadi. Ishlatish: /dxids call of duty")
    await say_chunks(m, rows[:60])
@dp.message(Command("dxico"))
async def dx_ico_set(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID: return
    a = (command.args or "").split()
    if len(a) != 2 or not a[1].startswith("https://") or not any(x["id"] == a[0] for x in all_games()):
        return await m.answer("Ishlatish: /dxico o'yin_id https://rasm-havolasi.png")
    D.icon_set(a[0], a[1]); p = os.path.join(ICO_DIR, a[0])
    for f in (p, p + ".ct"):
        if os.path.exists(f): os.remove(f)
    await m.answer(f"✅ {a[0]} uchun rasm saqlandi.")
@dp.message(Command("dxicons"))
async def dx_icons_cmd(m: Message):
    if m.from_user.id != C.ADMIN_ID or not DX.enabled(): return
    await m.answer("🖼 Ikonkalar olinyapti...")
    ok, tot, sample = await dx_icons()
    for f in os.listdir(ICO_DIR) if os.path.isdir(ICO_DIR) else []: os.remove(os.path.join(ICO_DIR, f))   # eski keshni tozalaydi
    await m.answer(f"✅ Rasm bog'landi: {ok} / {tot}" + (f"\n⚠ Donatix javobida rasm havolasi topilmadi.\n<code>{H.escape(sample)}</code>\nShu xabarni menga yuboring." if not ok else ""), parse_mode="HTML")

async def dx_sync(only=None):
    """Donatix'dan o'yinlar va paketlarni oladi (miqdorlari Donatix'dagidek, region bo'yicha). {o'yin_id: (soni, regionlar, namuna, manba) | xato matni}"""
    rep = {}
    if not cfg_rate(): return {"_": "USD_TJS yozilmagan (Render → Environment)"}
    for gm in C.DX_GAMES:
        if only and gm["id"] != only: continue
        cfg = D.dxgame_get(gm["id"]); cat = (cfg["cat"] if cfg else "") or gm.get("cat", ""); qq = (cfg["q"] if cfg else "") or gm.get("q", "")
        kind = gm["kind"]; tg = kind.startswith("telegram"); found_all = None
        try:
            if tg: prods = [p for p in await DX.products(kind=kind, pages=1, limit=100) if str(p.get("kind") or kind) == kind]
            else:
                prods = await DX.products(category=cat) if cat else []
                if not prods and qq:
                    found_all = await DX.products(q=qq)
                    prods = [p for p in found_all if dx_match(p, gm, cat, qq)]
            prods = [p for p in prods if p.get("product_id")]
            if not prods:
                hint = ""
                if found_all:
                    cats = {}
                    for p in found_all: cats.setdefault(str(p.get("category_id")), str(p.get("category_name") or ""))
                    hint = ". Qidiruvda topilgan kategoriyalar: " + ", ".join(f"{k} ({v})" for k, v in list(cats.items())[:8]) + f" → /dxcat {gm['id']} kategoriya_id"
                rep[gm["id"]] = "Donatix'da mahsulot topilmadi" + hint; continue
            regs = [p_region(p) for p in prods]; src = "region" if any(regs) else ""
            if not any(regs):   # region maydoni yo'q: kategoriya nomidagi qo'shimchadan olamiz (free_fire_cis -> CIS)
                cats = [str(p.get("category_id") or "") for p in prods]
                if len(set(cats)) > 1:
                    pre = os.path.commonprefix(cats)
                    regs = [(c[len(pre):].strip("_- ") or str(p.get("category_name") or "")).upper() for c, p in zip(cats, prods)]; src = "kategoriya"
            if not any(regs):   # nom oxiridagi (CIS) / [Global]
                nm = [re.search(r"[\(\[]([^\)\]]{2,20})[\)\]]\s*$", str(p.get("name") or "")) for p in prods]
                if sum(1 for x in nm if x) * 2 >= len(prods) and any(nm): regs = [x.group(1).upper() if x else "" for x in nm]; src = "nom"
            best = {}
            for p, rg in zip(prods, regs):
                try: usd = float(p.get("price_usd") or 0)
                except Exception: usd = 0
                if usd <= 0: continue
                name = str(p.get("name") or p.get("title") or p["product_id"]); emo = p.get("emoji") or ""
                shown = name if (not emo or emo in name) else f"{name} {emo}"
                title = str(p.get("region_title") or rg)
                row = (p["product_id"], gm["id"], rg, title, shown, tab_for(name, "" if str(p["product_id"]).startswith("az:") else emo, kind), emo, usd,
                       json.dumps(p.get("fields") or [], ensure_ascii=False), kind, _qty(name), int(p.get("min_quantity") or 0), int(p.get("max_quantity") or 0))
                k = (rg, shown)
                if k not in best or usd < best[k][7]: best[k] = row   # bir xil paket takrorlansa eng arzonini qoldiramiz
            rows = list(best.values())
            if not rows: rep[gm["id"]] = "Donatix'da mahsulot topilmadi"; continue
            D.dxcat_replace(gm["id"], rows)
            rep[gm["id"]] = (len(rows), sorted({r[2] for r in rows if r[2]}), rows[0], src or "yo'q")
        except Exception as e:
            logging.exception("dx_sync"); rep[gm["id"]] = f"xato: {e}"
    return rep
@owner
def dx_catalog():
    """Mini App uchun o'yinlar: Donatix'dan sinxronlanganlar (bo'lsa), qolganlari catalog.json dan."""
    dyn = {}
    for gm in all_games():
        rows = D.dxcat_items(gm["id"])
        if not rows or not cfg_rate(): continue
        kind = gm["kind"]; tg = kind.startswith("telegram")
        try: fl = json.loads(rows[0]["fields"] or "[]")
        except Exception: fl = []
        if not fl: fl = [{"key": "telegram_username" if tg else "player_id"}]
        g = {"id": gm["id"], "name": gm["name"], "sub": gm.get("sub", ""), "icon": gm.get("icon", "🎮"), "color": gm.get("color", "#334"), "kind": kind,
             "fields": [{"key": f.get("key"), "label": f.get("label") or ""} for f in fl if f.get("key") and re.fullmatch(r"\w+", str(f.get("key")))], "nocheck": tg, "tabs": {}}
        if kind == "telegram_stars":
            r = rows[0]; lo, hi = r["qmin"] or 50, r["qmax"] or 10000
            g["stars"] = {"id": r["product_id"], "unit": r["price_usd"] * cfg_rate() * (1 + cfg_markup()), "min": lo, "max": hi, "presets": [p for p in (50, 100, 250, 500, 1000, 2500, 5000) if lo <= p <= hi] or [lo]}
            g["tabs"] = {"⭐": []}
        else:
            regs = []
            for r in rows:
                if r["region"] and r["region"] not in regs: regs.append(r["region"])
                g["tabs"].setdefault(r["tab"], []).append({"id": r["product_id"], "name": r["name"], "price": dx_price_tjs(r["price_usd"]), "region": r["region"]})
            regs.sort(key=lambda x: (0 if x.upper() == "CIS" else 1 if x.upper() == "GLOBAL" else 2, x))
            if regs: g["regions"] = regs; g["region_titles"] = {r["region"]: r["region_title"] for r in rows if r["region"]}
        dyn[gm["id"]] = g
    cfg_ids = {x["id"] for x in C.DX_GAMES}
    return ([dyn[x["id"]] for x in all_games() if x["id"] in dyn and x["id"] in cfg_ids] + [x for x in C.CATALOG["games"] if x["id"] not in dyn]
            + [dyn[x["id"]] for x in all_games() if x["id"] in dyn and x["id"] not in cfg_ids])
@owner
def dx_find(gid, iid):
    gm = next((x for x in all_games() if x["id"] == gid), None); r = D.dxcat_get(str(iid or ""))
    return (gm, r) if gm and r and r["game_id"] == gid and cfg_rate() else None
def parse_fields(raw, keys):
    """Mijoz yuborgan maydonlarni tekshiradi (faqat ruxsat etilgan kalitlar, qisqa matn)."""
    if not isinstance(raw, dict): return None
    out = {}
    for k in keys:
        v = str(raw.get(k, "")).strip()
        if k == "telegram_username":
            v = v.lstrip("@")
            if not re.fullmatch(r"[A-Za-z0-9_]{5,32}", v): return None
            v = "@" + v
        elif not re.fullmatch(r"[#@\w.\-]{1,40}", v): return None
        out[k] = v
    return out
async def dx_check_fields(gid, sku, fields):
    key = (TN.current().id, gid, sku, json.dumps(fields, sort_keys=True)); now = time.time(); c = CHK.get(key)
    if c and now - c[0] < CHK_TTL: return c[1], c[2]
    res = await DX.account_check(sku, fields)
    logging.warning("idcheck %s fields=%s manba=%s sku=%s javob=%s nik=%r", gid, fields, "almaz" if str(sku).startswith("az:") else "donatix", sku, *res)
    if res[0] != "unv":
        if len(CHK) > 2000: CHK.clear()
        CHK[key] = (now, *res)
    return res
async def dx_place(oid, price, sku, fields, qty=None):
    try:
        prod = await DX.product(sku)
        if not prod: return await dx_manual(oid, "Donatix mahsuloti topilmadi")
        missing = [str(f.get("key")) for f in (prod.get("fields") or []) if f.get("key") not in fields]
        if missing: return await dx_manual(oid, "qo'shimcha maydon kerak: " + ", ".join(missing))
        if cfg_rate():
            try: cost = float(prod.get("price_usd")) * (qty or 1) * cfg_rate()
            except Exception: cost = None
            if cost is not None and price > 0 and cost > price:   # bepul (aksiya) buyurtmada tannarx tekshirilmaydi
                return await dx_manual(oid, f"tannarx {cost:.2f} TJS sotuv narxidan ({price:g}) yuqori")
        key = f"diavex-t{TN.current().id}-{oid}" if TN.current().id else f"diavex-{oid}"   # bir xil kalit: qayta urinishda pul ikki marta yechilmaydi (mijozlarning buyurtma raqamlari to'qnashmasligi uchun mijoz ID si qo'shiladi)
        for n in range(len(DX_RETRY) + 1):
            st, d = await DX.create_order(sku, fields, key, qty); code = DX.err_code(d)
            if st in (200, 201) and d and d.get("ok"):
                od = d.get("order") or {}
                if od.get("order_id") and D.dx_attach(oid, str(od["order_id"])):
                    if od.get("status") == "completed": await dx_done(oid)
                    elif od.get("status") == "failed": await dx_fail(oid, od.get("error") or "Donatix: failed")
                    return
                return await dx_manual(oid, "Donatix javobi tushunarsiz, panelni tekshiring")
            if st == 400 and code in ("player_not_found", "account_not_found"):
                return await dx_fail(oid, "bunday o'yinchi ID topilmadi")
            if not (st in (0, 429, 503) or code in TEMP_CODES):
                return await dx_manual(oid, f"{st} {code or (d or {}).get('error', '')}"[:200])
            if n < len(DX_RETRY): await asyncio.sleep(DX_RETRY[n])
        await dx_manual(oid, "Donatix javob bermadi. Buyurtma u yerda yaratilgan bo'lishi mumkin, avval Donatix panelida tekshiring (donat ikki marta yuborilmasin)")
    except Exception:
        logging.exception("dx_place failed"); await dx_manual(oid, "ichki xato (Render Logs'ni tekshiring)")
async def dx_poll_once():
    rows = D.q("SELECT id, dx_id, ts FROM orders WHERE status='processing' AND dx_id!='' ORDER BY id LIMIT 40").fetchall()
    for o in rows:
        st, d = await DX.order_status(o["dx_id"])
        if st == 200 and d and d.get("ok"):
            od = d.get("order") or {}; s = od.get("status")
            if s == "completed": await dx_done(o["id"]); continue
            if s == "failed": await dx_fail(o["id"], od.get("error") or "Donatix: failed"); continue
        try: age = (datetime.now(timezone.utc) - datetime.strptime(o["ts"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)).total_seconds()
        except Exception: age = 0
        if age > 1800 and (TN.current().id, o["id"]) not in DX_WARNED:
            DX_WARNED.add((TN.current().id, o["id"])); await admin_say(f"⏰ Buyurtma #{o['id']} 30 daqiqadan beri Donatix'da bajarilmayapti (<code>{H.escape(str(o['dx_id']))}</code>). Panelda tekshiring.")
async def dx_worker():
    last_bal = 0; warned = 0; warned_az = 0; last_sync = time.time()
    while True:
        try:
            if DX.enabled():
                for t in TN.active():   # har bir mijozning "jarayonda" buyurtmalari kuzatiladi
                    try:
                        async with TN.use(t): await dx_poll_once()
                    except Exception: logging.exception("dx_poll t%s", t.id)
                async with TN.use(TN.OWNER):   # katalog va Donatix balansi faqat platforma egasiniki
                    if time.time() - last_sync > 1800:   # katalog va narxlar har 30 daqiqada yangilanadi
                        last_sync = time.time()
                        for gid in D.dxcat_game_ids():
                            if not gid.startswith("g_"): await dx_sync(gid)
                        await dx_import(create=False)
                    if time.time() - last_bal > 600:
                        last_bal = time.time(); b = await DX.balance() if C.DONATIX_KEY else None
                        if DX.az_enabled():
                            ab = await DX.az_balance()
                            if ab is not None and ab < getattr(C, "AZ_MIN_BALANCE", 30.0) and time.time() - warned_az > 6 * 3600:
                                warned_az = time.time(); await admin_say(f"⚠ Almaz TJ balansi kam: {ab:.2f} TJS. To'ldiring, aks holda buyurtmalar qo'lda keladi.")
                        if b is not None and b < C.DX_MIN_BALANCE and time.time() - warned > 6 * 3600:
                            warned = time.time(); await admin_say(f"⚠ Donatix balansi kam: ${b:.2f}. To'ldiring, aks holda buyurtmalar qo'lda keladi.")
            async with TN.use(TN.OWNER): await mirror_sync()
        except Exception: logging.exception("dx_worker")
        await asyncio.sleep(8)
def diavex_balance(uid):
    """Mijozning platforma (DIAVEX SHOP) botidagi balansi."""
    try:
        with TN.use(TN.OWNER): r = D.q("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()
        return round(r[0], 2) if r else 0.0
    except Exception: return 0.0
async def wholesale_place(t, oid, gname, product, pid, wc, fj, qty, iname, nick, fields, sku, stars):
    """Mijoz buyurtmasi platforma egasida oddiy buyurtma bo'lib yoziladi, egasiga odatdagi xabar boradi va Donatix'ga yuboriladi. None = balans yetmadi."""
    async with TN.use(TN.OWNER):
        D.user(t.owner_uid, "")
        woid = D.buy_wholesale(t.owner_uid, f"{gname} {product} 🏪@{t.bot_username}", pid, wc, gname, iname, fj, qty, t.id, oid)
        if not woid: return None
        if nick: D.q("UPDATE orders SET nick=? WHERE id=?", (nick, woid))
        try:
            cap = order_caption(woid, gname, product, pid, wc, t.owner_uid, f"🏪 @{t.bot_username} (mijoz #{t.id})", "—", now_s(), nick)
            await bot.send_message(C.ADMIN_ID, cap + "\n\n🤖 <i>Donatix orqali avto yuborilmoqda...</i>", parse_mode="HTML")
        except Exception: logging.exception("wholesale_place: egaga xabar yuborilmadi")
        tk = asyncio.create_task(dx_place(woid, wc, sku, fields, qty if stars else None)); TASKS.add(tk); tk.add_done_callback(TASKS.discard)   # OWNER kontekstida ishlaydi
        return woid
async def mirror_sync():
    """Platforma egasidagi buyurtma tugagach (bajarildi/bekor), natijani mijoz botidagi xaridor buyurtmasiga uzatadi. Qayta ishga tushganda ham yo'qolmaydi."""
    rows = D.q("SELECT id, src_tid, src_oid, status FROM orders WHERE src_tid>0 AND src_sync=0 AND status IN ('done','cancelled') ORDER BY id LIMIT 30").fetchall()
    for r in rows:
        t = TN.get(r["src_tid"])
        try:
            if t is not None:
                async with TN.use(t):
                    if r["status"] == "done": await dx_done(r["src_oid"])
                    else: await dx_fail(r["src_oid"], "yetkazib berish bekor qilindi")
            D.q("UPDATE orders SET src_sync=1 WHERE id=?", (r["id"],))
        except Exception: logging.exception("mirror_sync buyurtma %s", r["id"])
async def order(r):
    d = await r.json(); uid = r["u"]["id"]; tg = r["tg"]
    gid = str(d.get("game") or ""); iid = str(d.get("item") or "")
    rw = bool(d.get("reward"))   # do'stlar aksiyasi: bepul 110 💎
    if rw:
        if not C.REWARD_ON or TN.current().id: return web.json_response({"error": "bad"})   # aksiya faqat platforma egasida (mijozda tannarx ulgurji balansdan ketadi)
        gid = C.REWARD_GAME   # mahsulot faqat serverdan (mijoz almashtira olmaydi)
    fg = next((x for x in final_catalog() if x["id"] == gid), None)   # admin o'zgartirishlari bilan (narx, yashirin mahsulot)
    if not fg: return web.json_response({"error": "bad"})
    if rw:
        ri = reward_item(fg)
        if not ri: return web.json_response({"error": "noreward"})
        iid = ri["id"]
    stars = bool(fg.get("stars")) and fg["stars"]["id"] == iid
    it = None if stars else next((i for items in fg["tabs"].values() for i in items if i["id"] == iid), None)
    if not stars and not it: return web.json_response({"error": "bad"})
    if fg.get("clan") and d.get("ack") is not True: return web.json_response({"error": "bad"})   # klan xizmati: mijoz shartlarga rozi bo'lishi shart
    src = "stars" if stars else it["src"]
    nick = ""; qty = 1; fj = ""; sku = None
    if src in ("dx", "stars"):   # Donatix'dan olingan mahsulot
        dyn = dx_find(gid, iid)
        if not dyn: return web.json_response({"error": "bad"})
        gm, row = dyn; kind = row["kind"]
        try: fl = [f.get("key") for f in json.loads(row["fields"] or "[]") if f.get("key")]
        except Exception: fl = []
        fields = parse_fields(d.get("fields"), fl or ["telegram_username" if kind.startswith("telegram") else "player_id"])
        if not fields: return web.json_response({"error": "bad"})
        if stars:
            try: qty = int(d.get("qty"))
            except Exception: return web.json_response({"error": "bad"})
            if not (row["qmin"] <= qty <= row["qmax"]): return web.json_response({"error": "bad"})
            price = max(0.1, math.ceil(fg["stars"]["unit"] * qty * 10 - 1e-9) / 10)
        else: price = it["price"]
        region = row["region"] or ""
        gname = fg["name"]; iname = (it["name"] if it else row["name"]) + (f" × {qty}" if stars else "")
        product = iname + (f" [{region}]" if region else ""); pid = " / ".join(fields.values())
        if not kind.startswith("telegram"):
            st, nick = await dx_check_fields(gm["id"], row["product_id"], fields)
            if st == "noid": return web.json_response({"error": "noid"})
        sku = row["product_id"] if (DX.enabled() and DXSTATE["on"]) else None
        fj = json.dumps(fields, ensure_ascii=False)
    elif src == "cust":   # admin qo'lda qo'shgan mahsulot (sku bo'lsa Donatix orqali avto)
        fields = parse_fields(d.get("fields"), [f["key"] for f in (fg.get("fields") or []) if f.get("key")] or ["player_id"])
        if not fields: return web.json_response({"error": "bad"})
        region = it.get("region") or ""; gname = fg["name"]; iname = it["name"]; price = it["price"]; stars = False
        product = iname + (f" [{region}]" if region else ""); pid = " / ".join(fields.values())
        sku = it.get("sku") or None
        if sku and not (DX.enabled() and DXSTATE["on"]): sku = None
        fj = json.dumps(fields, ensure_ascii=False)
    else:   # catalog.json dagi mahsulot
        pid = str(d.get("pid") or "").strip()
        if not (pid.isdigit() and 5 <= len(pid) <= 14): return web.json_response({"error": "bad"})
        rl = fg.get("regions") or []
        region = d.get("region") if d.get("region") in rl else (rl[0] if rl else "")
        gname = fg["name"]; iname = it["name"]; price = it["price"]; stars = False
        product = iname + (f" [{region}]" if region else "")
        sg = next((x for x in C.CATALOG["games"] if x["id"] == gid), {}); rr = region if region in (sg.get("regions") or []) else ""
        st, nick = ("unv", "") if fg.get("clan") else await check_id(gid, pid, rr)   # ID ni server o'zi tekshiradi (klan ID ni tekshirib bo'lmaydi)
        if st == "noid": return web.json_response({"error": "noid"})
        sku = dx_resolve(iid, rr); fields = {"player_id": pid}   # Donatix'ga bog'langan bo'lsa avto
    if rw:
        if stars or fg.get("clan"): return web.json_response({"error": "bad"})
        price = 0.0; iname = "🎁 " + iname; product = "🎁 " + product
    wc = 0.0
    if TN.current().id:   # mijoz boti: faqat avto-yetkaziladigan mahsulot, ulgurji narx mijozning ulgurji balansidan yechiladi
        if not sku: return web.json_response({"error": "closed"})
        if stars: wc = _up(fg["stars"]["auto"] * qty)
        else:
            wc = it.get("wholesale") or 0
            if not wc: return web.json_response({"error": "bad"})
        if wc > price + 1e-9: return web.json_response({"error": "bad"})   # sotuv narxi ulgurjidan past bo'lmasin (himoya)
    oid = D.buy(uid, f"{gname} {product}", pid, price, gname, iname, fj, qty, reward=((C.REWARD_NEED, C.REWARD_NEED_PAID, C.REWARD_REPEAT) if rw else None))  # narx serverdan olinadi
    if oid == -1: return web.json_response({"error": "pending"})
    if oid == -3: return web.json_response({"error": "noreward"})   # sovg'a yo'q yoki allaqachon olingan
    if oid == -2: return web.json_response({"error": "busy"})   # takroriy so'rov: birinchisi allaqachon o'tgan
    if not oid: return web.json_response({"error": "funds", "need": price, "balance": round(D.user(uid)["balance"], 2)})
    if wc:   # mijoz botida: buyurtma DIAVEX SHOP'dan oddiy xarid kabi qilinadi (mijozning DIAVEX SHOP balansidan yechiladi, Donatix'ga shu yerdan ketadi)
        wo = await wholesale_place(TN.current(), oid, gname, product, pid, wc, fj, qty, iname, nick, fields, sku, stars)
        if wo is None:   # DIAVEX SHOP'dagi balans yetmadi: xaridorning puli qaytariladi
            D.cancel_order(oid)
            bal = diavex_balance(TN.current().owner_uid)
            asyncio.create_task(admin_say(f"⚠️ <b>DIAVEX SHOP balansingizda mablag' yetarli emas</b> ({bal:.2f} TJS, kerak {wc:.2f}). Buyurtma #{oid} bekor qilindi, xaridorning puli qaytarildi.\nBalansni asosiy botda «Hisobni to'ldirish» orqali to'ldiring."))
            return web.json_response({"error": "closed"})
        D.q("UPDATE orders SET wcost=? WHERE id=?", (wc, oid))
        nb = diavex_balance(TN.current().owner_uid)
        if nb < WALLET_LOW and time.time() - WALLET_WARN.get(TN.current().id, 0) > 6 * 3600:
            WALLET_WARN[TN.current().id] = time.time()
            asyncio.create_task(admin_say(f"⚠️ DIAVEX SHOP balansingiz kam: <b>{nb:.2f}</b> TJS. Tugasa, xaridorlar buyurtma bera olmaydi."))
    if nick: D.q("UPDATE orders SET nick=? WHERE id=?", (nick, oid))
    full = f"{tg.get('first_name', '')} {tg.get('last_name', '')}".strip() or "—"
    un = f"@{tg['username']}" if tg.get("username") else "—"
    try:
        cap = order_caption(oid, gname, product, pid, price, uid, full, un, now_s(), nick)
        if sku: await bot.send_message(C.ADMIN_ID, cap + "\n\n🤖 <i>Donatix orqali avto yuborilmoqda...</i>", parse_mode="HTML")
        else: await bot.send_message(C.ADMIN_ID, cap, parse_mode="HTML", reply_markup=order_kb(oid))
    except Exception:
        logging.exception("order: admin send failed"); D.cancel_order(oid)   # pul qaytariladi
        return web.json_response({"error": "send"})
    try: D.save_id(uid, gid, pid, fj or json.dumps(fields, ensure_ascii=False), region, nick)   # oxirgi 3 ta ID (nik bilan)
    except Exception: logging.exception("save_id failed")
    await notify(uid, "acc", D.q("SELECT * FROM orders WHERE id=?", (oid,)).fetchone())
    asyncio.create_task(check_sus_order(uid, price))
    if sku and not wc:   # mijoz buyurtmasi Donatix'ga DIAVEX SHOP buyurtmasi orqali ketadi (wholesale_place)
        t = asyncio.create_task(dx_place(oid, price, sku, fields, qty if stars else None)); TASKS.add(t); t.add_done_callback(TASKS.discard)
    return web.json_response({"ok": True, "balance": round(D.user(uid)["balance"], 2), "price": price, "game": gname, "item": iname, "nick": nick, "reward": rw})

_AMT_RE = re.compile(r"^\d{1,9}(\.\d{1,2})?$", re.ASCII)
def parse_amount(v):
    """Summani qat'iy o'qiydi: 10, "10", " 10 ", "10,5", 10.5 -> qabul; "10a", "1e5", "10.999", nan, inf, manfiy -> (None, 'fmt')."""
    if isinstance(v, bool) or v is None: return None, "fmt"
    if isinstance(v, float):
        if not math.isfinite(v): return None, "fmt"
        v = format(v, "f") if "e" in repr(v).lower() else repr(v)
    s = str(v).strip().replace(",", ".")
    if s.endswith(".0"): s = s[:-2]
    if not _AMT_RE.match(s): return None, "fmt"
    return float(s), None
def amount_error(a):
    return {"error": "range", "min": getattr(C, "TOPUP_MIN", 5.0), "max": getattr(C, "TOPUP_MAX", 5000.0)} if not (getattr(C, "TOPUP_MIN", 5.0) <= a <= getattr(C, "TOPUP_MAX", 5000.0)) else None
async def topup(r):
    try: d = await r.json()
    except Exception: return web.json_response({"error": "bad"})
    if not isinstance(d, dict): return web.json_response({"error": "bad"})
    a, err = parse_amount(d.get("amount"))
    if err: return web.json_response({"error": err})
    e = amount_error(a)
    if e: return web.json_response(e)   # chegara tekshiruvi to'lov rekvizitlari ko'rsatilishidan oldin
    x = next((p for p in C.PAY if p["id"] == d.get("method")), None)
    if not x: return web.json_response({"error": "bad"})
    if x["id"] == "dc" and C.DC_AUTO and a != int(a): return web.json_response({"error": "int"})
    if D.has_pending(r["u"]["id"]): return web.json_response({"error": "pending"})
    pa = a if x["cur"] == "TJS" else round(a / C.RATE)
    extra = {}
    if x["id"] == "dc" and C.DC_AUTO:   # avto-rejim: noyob summa + DC to'lov havolasi
        o = D.dc_create(r["u"]["id"], int(a))
        if not o: return web.json_response({"error": "busy"})
        pa = o["unique_amount"]; a = o["base_amount"]
        extra = {"auto": True, "exp": int(o["expires_at"]), "link": f"https://pay.dc.tj/?a={urllib.parse.quote(C.DC_ADMIN_PHONE)}&s={pa:.2f}&c=ID{D.cid(r['u']['id'])}&f1={C.DC_F1}"}
    return web.json_response({**extra, "ok": True, "id": 0, "amount": a, "pay": pa, "cur": x["cur"], "type": x["type"], "value": x["value"], "holder": x["holder"], "name": x["name"], "icon": x["icon"], "color": x["color"], "method": x["id"]})
def _digits(s): return re.sub(r"\D", "", str(s or ""))
def ai_report(res, want, value):
    """AI natijasini admin uchun matnga aylantiradi (qaror admin'da qoladi)."""
    if not res: return "🤖 AI tekshiruv: natija olinmadi"
    e = H.escape; L = []; warn = False
    if res.get("is_receipt") is False: L.append("🚨 Bu o'tkazma cheki emasga o'xshaydi"); warn = True
    if res.get("status") == "failed": L.append("⚠ O'tkazma muvaffaqiyatsiz ko'rinadi"); warn = True
    amt = res.get("amount")
    if isinstance(amt, (int, float)):
        if abs(float(amt) - want) > 0.01: L.append(f"⚠ Summa mos emas: chekda {amt:g}, so'ralgan {want:g}"); warn = True
    elif res.get("is_receipt") is not False: L.append("⚠ Summa chekdan o'qilmadi"); warn = True
    rcp, mine = _digits(res.get("recipient")), _digits(value)
    if mine and rcp and mine[-4:] not in rcp: L.append("⚠ Qabul qiluvchi raqam bizniki bilan mos emas"); warn = True
    try:
        dt = datetime.strptime(str(res.get("date")), "%Y-%m-%d %H:%M"); now = datetime.now(timezone(timedelta(hours=C.TZ_HOURS))).replace(tzinfo=None)
        if dt > now + timedelta(hours=1): L.append("⚠ Chek sanasi kelajakda"); warn = True
        elif dt < now - timedelta(hours=36): L.append("⚠ Chek eski (36 soatdan ortiq)"); warn = True
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    ts = [str(x) for x in (res.get("tamper_signs") or [])][:3]
    if ts: L.append("⚠ Tahrir belgilari: " + e(", ".join(ts))); warn = True
    info = []
    if isinstance(amt, (int, float)): info.append(f"summa {amt:g} {e(str(res.get('currency') or ''))}".strip())
    if res.get("date"): info.append("sana " + e(str(res["date"])))
    if res.get("recipient"): info.append("qabul qiluvchi " + e(str(res["recipient"])))
    return ("🤖 <b>AI tekshiruv:</b> " + ("⚠ <b>shubhali</b>" if warn else "✅ <b>mos keladi</b>")) + ("\n" + "\n".join(L) if L else "") + ("\n<i>Chekda: " + "; ".join(info) + "</i>" if info else "")
async def agent2_try(tid, res, want):
    """AGENT 2: AI o'qigan chekni Agent 1 (DC daftari)dan so'rab tekshiradi: 'shu summa, shu vaqtda pul tushdimi?'
    Hammasi mos va kirim bo'sh bo'lsa — balansni to'ldiradi. Aks holda None (admin qo'lda tekshiradi)."""
    try:
        if not (C.DC_AUTO and getattr(C, "AUTO_RECEIPT", True)) or not isinstance(res, dict): return None
        W = "🤖 <b>Agent 2 (chek tekshiruvchi)</b>"; tag = f"#{tid}"
        t = D.q("SELECT * FROM topups WHERE id=? AND status='pending'", (tid,)).fetchone()
        if not t or t["method"] != "dc" or t["amount"] > getattr(C, "AUTO_RECEIPT_MAX", 300.0):
            if t and t["method"] == "dc": await office(W, f"{tag}: summa limitdan katta ({t['amount']:g}) — qo'lda tekshiring")
            return None
        if res.get("is_receipt") is not True or res.get("status") != "success" or res.get("tamper_signs"):
            await office(W, f"{tag}: chek muvaffaqiyatli to'lov emas yoki shubhali — qo'lda tekshiring"); return None
        amt, date = res.get("amount"), res.get("date")
        if not isinstance(amt, (int, float)) or abs(float(amt) - t["amount"]) > 0.004 or not date:
            await office(W, f"{tag}: chekdagi summa ({amt}) so'ralgan ({t['amount']:g}) bilan mos emas yoki sana yo'q — qo'lda"); return None
        ts = datetime.strptime(str(date)[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone(timedelta(hours=C.TZ_HOURS))).timestamp()
        now = time.time()
        if ts > now + 180 or now - ts > 3 * 3600:          # kelajak yoki 3 soatdan eski chek — qo'lda
            await office(W, f"{tag}: chek sanasi ({date}) mos emas (3 soatdan eski yoki kelajak) — qo'lda"); return None
        rows = D.ledger_find(int(round(t["amount"] * 100)), ts - 15 * 60, ts + 15 * 60)
        if len(rows) != 1:                                              # topilmadi yoki bir nechta (noaniq) — qo'lda
            await office(W, f"{tag}: Agent 1 daftarida {t['amount']:g} TJS uchun mos kirim " + ("topilmadi" if not rows else f"{len(rows)} ta, noaniq") + " — qo'lda tekshiring"); return None
        who = f"topup:{tid}"
        if not D.ledger_claim(rows[0]["id"], who): return None
        ok = D.approve_topup(tid, C.REF_PERCENT)
        if not ok:
            st = D.q("SELECT status FROM topups WHERE id=?", (tid,)).fetchone()
            if not st or st["status"] != "done": D.ledger_release(rows[0]["id"], who)
            return None
        await office(W, f"{tag}: ✅ {t['amount']:g} TJS daftardan topildi — balans avtomat to'ldirildi (ID {D.cid(t['uid'])})")
        return ok
    except Exception:
        logging.exception("agent2_try"); return None
async def rcpt_ai_task(tid, msg_id, cap, kb, raw, want, value):
    try:
        res = await AI.analyze(raw, "image/png" if raw[:4] == b"\x89PNG" else "image/jpeg")
        txt = ai_report(res, want, value)
        if not res: await office("🤖 <b>Agent 2 (chek tekshiruvchi)</b>", f"#{tid}: AI chekni o'qiy olmadi (kalit/limit yoki rasm) — qo'lda tekshiring")
        try:   # xuddi shu chekning boshqa rasmi (qayta saqlangan/tahrirlangan) avval ishlatilganmi?
            if res and isinstance(res.get("amount"), (int, float)) and res.get("date"):
                fp = "ai:" + re.sub(r"\s+", " ", f"{float(res['amount']):g}|{res['date']}|{res.get('sender') or ''}|{res.get('recipient') or ''}".lower())[:200]
                old_t = D.rhash_get(fp)
                if old_t and old_t != tid: txt += f"\n🚨 <b>DIQQAT: chekdagi summa, sana va ism avval #{old_t} to'lovda ishlatilgan. Bu takroriy chek bo'lishi mumkin!</b>"
                else: D.rhash_add(fp, tid)
        except Exception: logging.exception("receipt dup check")
        t0 = D.q("SELECT * FROM topups WHERE id=?", (tid,)).fetchone()
        if t0 and t0["method"] == "dc":   # havola orqali allaqachon avto-to'langanmi? (ikki marta qo'shilmasin)
            po = D.q("SELECT * FROM dc_orders WHERE user_id=? AND status='paid' AND paid_at>?", (t0["uid"], time.time() - 7200)).fetchone()
            if po: txt += f"\n🚨 <b>DIQQAT: bu mijozga {po['base_amount']} TJS to'lov havolasi orqali allaqachon avtomat qo'shilgan. Bu takroriy to'lov bo'lishi mumkin — tasdiqlamang!</b>"
        if "DIQQAT" not in txt and "shubhali" not in txt.split("\n")[0]:
            au = await agent2_try(tid, res, want)
            if au:
                await tell(au["uid"], "okd", amt=f"{au['amount']:.2f}", no=tid)
                await auto_note("chek (Agent 2)", au["uid"], au["amount"], f"🧾 To'lov #{tid} · DC daftari bilan mos")
                await bot.edit_message_caption(chat_id=C.ADMIN_ID, message_id=msg_id, caption=cap + "\n\n" + txt + "\n\n✅ <b>Agent 2: DC daftaridan topildi — avtomat tasdiqlandi</b>", parse_mode="HTML", reply_markup=None)
                return
        t = D.q("SELECT status FROM topups WHERE id=?", (tid,)).fetchone()
        if "shubhali" in txt.split("\n")[0] or "DIQQAT" in txt:   # shubhali chek: ✅ bosilganda yana bir bor so'raladi
            kb = rcpt_kb(tid, True)
        for _ in range(3):   # admin AI'dan oldin bosgan bo'lsa, "Tasdiqlandi" yozuvi o'chib ketmasin
            st = t["status"] if t else None
            tail = {"done": "\n\n✅ <b>Tasdiqlandi</b>", "rejected": "\n\n❌ <b>Rad etildi</b>"}.get(st, "")
            await bot.edit_message_caption(chat_id=C.ADMIN_ID, message_id=msg_id, caption=cap + "\n\n" + txt + tail, parse_mode="HTML", reply_markup=kb if st == "pending" else None)
            t = D.q("SELECT status FROM topups WHERE id=?", (tid,)).fetchone()
            if (t["status"] if t else None) == st: break
    except Exception: logging.exception("rcpt_ai_task")
async def receipt_api(r):
    d = await r.json(); uid = r["u"]["id"]; tg = r["tg"]
    if not isinstance(d, dict): return web.json_response({"error": "bad"})
    a, err = parse_amount(d.get("amount"))
    if err: return web.json_response({"error": err})
    if amount_error(a): return web.json_response(amount_error(a))
    x = next((p for p in C.PAY if p["id"] == d.get("method")), None)
    try: raw = base64.b64decode(str(d.get("image", "")).split(",")[-1], validate=True)
    except Exception: raw = b""
    if not x or not 1000 < len(raw) < 6_000_000 or not (raw[:3] == b"\xff\xd8\xff" or raw[:4] == b"\x89PNG"):
        return web.json_response({"error": "bad"})
    h = hashlib.sha256(raw).hexdigest()
    if D.rhash_get(h): return web.json_response({"error": "dup"})   # shu chek avval ishlatilgan
    tid = D.add_topup(uid, a, x["id"])
    if tid == -1: return web.json_response({"error": "pending"})
    if x["id"] == "dc": D.dc_cancel_user(uid)   # chek yuborildi: avto-buyurtma yopiladi, ikki marta to'lanmasin
    asyncio.create_task(check_sus_topup(uid, a))
    e = H.escape
    when = datetime.now(timezone(timedelta(hours=C.TZ_HOURS))).strftime("%d.%m.%Y %H:%M")
    full = f"{tg.get('first_name', '')} {tg.get('last_name', '')}".strip() or "—"
    un = f"@{tg['username']}" if tg.get("username") else "—"
    cap = (f"💳 <b>Balans to'ldirish #{tid}</b>\n🏦 Usul: <b>{e(x['name'].upper())}</b>\n💵 Mablag': <b>{a:g} TJS</b>\n"
           f"🆔 ID: <code>{D.cid(uid)}</code>\n✈️ Telegram ID: <code>{uid}</code>\n👤 Ism: {e(full)}\n🔗 Username: {e(un)}\n🕒 Vaqt: {when}")
    kb = rcpt_kb(tid)
    if AI.enabled(): cap += "\n\n🤖 AI tekshirmoqda..."
    try: sent = await bot.send_photo(C.ADMIN_ID, BufferedInputFile(raw, "receipt.jpg"), caption=cap, parse_mode="HTML", reply_markup=kb)
    except Exception:
        logging.exception("receipt: admin send failed"); D.q("DELETE FROM topups WHERE id=?", (tid,))
        return web.json_response({"error": "send"})
    D.rhash_add(h, tid)
    if AI.enabled():
        tk = asyncio.create_task(rcpt_ai_task(tid, sent.message_id, cap.replace("\n\n🤖 AI tekshirmoqda...", ""), kb, raw, a, x["value"])); TASKS.add(tk); tk.add_done_callback(TASKS.discard)
    await tell(uid, "rcv", no=tid, amt=f"{a:g}", method=f"{x['name']} ({T[lang_of(uid)]['kind_' + x['type']]})")
    return web.json_response({"ok": True})

# ---------- DC AVTO-TO'LDIRISH (MacroDroid) ----------
_DCT = {"uz": "✅ Balansingiz <b>{amt} TJS</b> ga to'ldirildi", "ru": "✅ Ваш баланс пополнен на <b>{amt} TJS</b>", "tg": "✅ Баланси шумо ба <b>{amt} TJS</b> пур карда шуд", "en": "✅ Your balance was topped up by <b>{amt} TJS</b>"}
for _l, _v in _DCT.items(): T[_l]["dcpaid"] = _v
_DC_AMT = re.compile(r"(?<![\d.,])(\d{1,6})[.,](\d{2})(?!\d)")
async def dc_webhook(r):
    sec = r.headers.get("x-secret", "")
    if not C.DC_WEBHOOK_SECRET: return web.json_response({"error": "off"}, status=503)
    if not hmac.compare_digest(sec.encode(), C.DC_WEBHOOK_SECRET.encode()):
        if _rl(bad_auth, client_ip(r), 20): return web.json_response({"error": "rate"}, status=429)
        return web.json_response({"error": "auth"}, status=401)
    try: text = str((await r.json()).get("text", ""))[:1000]
    except Exception: return web.json_response({"error": "bad"}, status=400)
    ent = D.ledger_add(text)   # Agent 1: har bir bildirishnoma daftarga yoziladi (Kod bo'yicha dublikat rad etiladi)
    A1 = "📒 <b>Agent 1 (DC daftari)</b>"
    if ent is None:
        await office(A1, "takroriy bildirishnoma — e'tiborga olinmadi"); return web.json_response({"ok": True, "result": "dup"})
    if ent["direction"] == "in" and ent["ucents"]: await office(A1, f"kirim yozildi: <b>{ent['ucents'] / 100:.2f} TJS</b>" + (f", jo'natuvchi: {H.escape(str(ent['sender']))}" if ent["sender"] else ""))
    else: await office(A1, "bildirishnoma yozildi (kirim emas, e'tiborsiz)")
    lid = ent["id"]
    D.dc_expire()
    cands = [ent["ucents"]] if ent["direction"] == "in" and ent["ucents"] else []   # faqat 'Zachislenie' va faqat 'Summa' (Balans/Komis emas)
    res, o = None, None
    for uc in cands:
        res, o = D.dc_pay(uc, C.REF_PERCENT)
        if res: break
    if res == "paid":
        D.ledger_claim(lid, f"order:{o['id']}")
        await tell(o["user_id"], "dcpaid", amt=f"{o['base_amount']:g}")
        await office(A1, f"havola to'lovi: ID {D.cid(o['user_id'])} +{o['base_amount']:g} TJS avtomat qo'shildi")
        await auto_note("havola (DC)", o["user_id"], o["base_amount"], f"🔢 To'langan: {o['unique_amount']:.2f} TJS")
    elif res == "late":
        await office(A1, f"⚠️ muddati o'tgan buyurtmaga pul tushdi ({o['unique_amount']:.2f}) — qo'shilmadi, admin tekshirsin")
        try: await bot.send_message(C.ADMIN_ID, f"⚠️ DC: muddati o'tgan buyurtmaga pul tushdi, AVTOMAT QO'SHILMADI.\nMijoz: <code>{o['user_id']}</code>\nSumma: {o['unique_amount']:.2f} (asos {o['base_amount']})\nMatn: {H.escape(text)}\nTekshirib, kerak bo'lsa qo'lda to'ldiring.", parse_mode="HTML")
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    elif not res: logging.info("dc-webhook: mos buyurtma topilmadi: %s", text[:200])
    return web.json_response({"ok": True, "result": res or "nomatch"})

# ---------- AKKAUNT BOZORI ----------
_MKT = {
 "uz": dict(mk_ok="✅ <b>E'loningiz tasdiqlandi</b> va bozorga chiqdi:\n{title}", mk_no="❌ <b>E'loningiz rad etildi:</b> {title}\nMa'lumotlarni to'g'rilab qayta yuboring.",
            mk_sold="💰 <b>Akkauntingiz sotildi!</b>\n{title}\nBalansingizga <b>+{amt} TJS</b> tushdi (komissiya {fee}%).", mk_bought="🛒 <b>Siz sotib oldingiz:</b> {title}\n\n🔐 Akkaunt ma'lumotlari:\n<code>{secret}</code>\n\nIlovada ham: Akkauntlar → Mening e'lonlarim."),
 "ru": dict(mk_ok="✅ <b>Ваше объявление одобрено</b> и опубликовано:\n{title}", mk_no="❌ <b>Объявление отклонено:</b> {title}\nИсправьте данные и отправьте заново.",
            mk_sold="💰 <b>Ваш аккаунт продан!</b>\n{title}\nНа баланс зачислено <b>+{amt} TJS</b> (комиссия {fee}%).", mk_bought="🛒 <b>Вы купили:</b> {title}\n\n🔐 Данные аккаунта:\n<code>{secret}</code>\n\nТакже в приложении: Аккаунты → Мои объявления."),
 "tg": dict(mk_ok="✅ <b>Эълони шумо тасдиқ шуд</b> ва ба бозор баромад:\n{title}", mk_no="❌ <b>Эълони шумо рад шуд:</b> {title}\nМаълумотро ислоҳ карда, бори дигар фиристед.",
            mk_sold="💰 <b>Аккаунти шумо фурӯхта шуд!</b>\n{title}\nБа баланс <b>+{amt} TJS</b> илова шуд (комиссия {fee}%).", mk_bought="🛒 <b>Шумо харидед:</b> {title}\n\n🔐 Маълумоти аккаунт:\n<code>{secret}</code>\n\nДар барнома низ: Аккаунтҳо → Эълонҳои ман."),
 "en": dict(mk_ok="✅ <b>Your listing was approved</b> and is live:\n{title}", mk_no="❌ <b>Your listing was rejected:</b> {title}\nFix the details and submit again.",
            mk_sold="💰 <b>Your account was sold!</b>\n{title}\n<b>+{amt} TJS</b> added to your balance ({fee}% fee).", mk_bought="🛒 <b>You bought:</b> {title}\n\n🔐 Account details:\n<code>{secret}</code>\n\nAlso in the app: Accounts → My listings."),
}
for _l, _v in _MKT.items(): T[_l].update(_v)
MK_HITS = {}; _MK_CACHE = {}; MK_GAMES = {"ff": "Free Fire", "pubg": "PUBG"}
def _mk_forbid(): return web.json_response({"error": "forbidden"}, status=403) if TN.current().id else None
def _mk_view(x, uid=None):
    return {"id": x["id"], "title": x["title"], "source": x["source"], "region": x["region"], "price": x["price"], "descr": x["descr"] or "", "game": x["game"] or "", "level": x["level"] or "",
            "n": len(json.loads(x["imgs"] or "[]")), "mine": x["seller"] == uid}
async def mk_list(r):
    if (f := _mk_forbid()): return f
    return web.json_response({"ok": True, "items": [_mk_view(x, r["u"]["id"]) for x in D.mk_active()], "fee": C.MARKET_FEE, "min": C.MARKET_MIN, "max": C.MARKET_MAX})
async def mk_mine_api(r):
    if (f := _mk_forbid()): return f
    sell, bought = D.mk_mine(r["u"]["id"])
    return web.json_response({"ok": True,
        "selling": [{**_mk_view(x), "status": x["status"]} for x in sell],
        "bought": [{**_mk_view(x), "secret": D.sec_dec(x["secret"])} for x in bought]})
async def mkimg(r):
    """E'londagi rasm: Telegram'dan olinadi (Render diskida saqlanmaydi). Faqat tasdiqlangan/sotilgan e'lonlar."""
    try: mid, n = int(r.match_info["id"]), int(r.match_info["n"])
    except ValueError: return web.Response(status=404)
    x = D.mk_get(mid)
    if not x or x["status"] not in ("active", "sold"): return web.Response(status=404)
    ids = json.loads(x["imgs"] or "[]")
    if not 0 <= n < len(ids): return web.Response(status=404)
    key = (mid, n); data = _MK_CACHE.get(key)
    if data is None:
        try:
            f = await bot.get_file(ids[n]); buf = io.BytesIO(); await bot.download_file(f.file_path, buf); data = buf.getvalue()
        except Exception: return web.Response(status=404)
        if len(_MK_CACHE) >= 80: _MK_CACHE.pop(next(iter(_MK_CACHE)))
        _MK_CACHE[key] = data
    return web.Response(body=data, content_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})
def _mk_txt(v, lo, hi):
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s if lo <= len(s) <= hi else None
async def mk_new(r):
    if (f := _mk_forbid()): return f
    uid = r["u"]["id"]
    try: d = await r.json()
    except Exception: return web.json_response({"error": "bad"})
    if not isinstance(d, dict): return web.json_response({"error": "bad"})
    game = d.get("game") if d.get("game") in MK_GAMES else None
    level = _mk_txt(d.get("level"), 1, 10); region = _mk_txt(d.get("region"), 2, 40); source = _mk_txt(d.get("source"), 2, 40)
    login = _mk_txt(d.get("login"), 3, 120); pw = str(d.get("password") or "").strip()[:120]
    descr = str(d.get("descr") or "").strip()[:600]
    price, err = parse_amount(d.get("price"))
    if not (game and level and region and source and login) or len(pw) < 3 or err: return web.json_response({"error": "fill"})
    title = f"{MK_GAMES[game]} · Lvl {level}"; secret = f"Login: {login}\nParol: {pw}"
    if not (C.MARKET_MIN <= price <= C.MARKET_MAX): return web.json_response({"error": "range", "min": C.MARKET_MIN, "max": C.MARKET_MAX})
    imgs = d.get("images") or []
    if not isinstance(imgs, list) or len(imgs) > 10 or not d.get("cover"): return web.json_response({"error": "imgs"})
    raws = []
    for im in [d.get("cover")] + imgs:   # birinchisi — muqova (16:9), keyin skrinshotlar
        try: raw = base64.b64decode(str(im).split(",")[-1], validate=True)
        except Exception: return web.json_response({"error": "imgs"})
        if not 1000 < len(raw) < 1_500_000 or not (raw[:3] == b"\xff\xd8\xff" or raw[:4] == b"\x89PNG"): return web.json_response({"error": "imgs"})
        raws.append(raw)
    if sum(map(len, raws)) > 7_000_000 or _rl(MK_HITS, uid, 4): return web.json_response({"error": "rate"})
    if D.q("SELECT COUNT(*) FROM market WHERE seller=? AND status IN('pending','active')", (uid,)).fetchone()[0] >= 5: return web.json_response({"error": "limit"})
    try:   # albom adminga yuboriladi; file_id'lar bazaga yoziladi (rasmlar Telegram'da saqlanadi)
        fids = []; n = len(raws); k = -(-n // 10); base, extra = divmod(n, k); pos = 0   # albom 10 tadan oshmasin
        for gi in range(k):
            part = raws[pos:pos + base + (1 if gi < extra else 0)]; pos += len(part)
            if len(part) == 1: sent = [await bot.send_photo(C.ADMIN_ID, BufferedInputFile(part[0], "0.jpg"))]
            else: sent = await bot.send_media_group(C.ADMIN_ID, [InputMediaPhoto(media=BufferedInputFile(b, f"{i}.jpg")) for i, b in enumerate(part)])
            fids += [mm.photo[-1].file_id for mm in sent]
    except Exception:
        logging.exception("mk album"); return web.json_response({"error": "server"})
    mid = D.mk_add(uid, title, source, region, price, descr, secret, fids, game, level)
    if mid == -1: return web.json_response({"error": "limit"})
    e = H.escape; tg = r["tg"]
    txt = (f"🛍 <b>Yangi akkaunt e'loni #{mid}</b>\n📝 {e(title)}\n🔑 Nimadan ochilgan: <b>{e(source)}</b>\n🌍 Region: <b>{e(region)}</b>\n💵 Narx: <b>{price:g} TJS</b>\n"
           f"📄 {e(descr) or '—'}\n🔐 Kirish ma'lumoti (akkauntga kirib tekshiring: haqiqiymi, ban emasmi):\n<code>{e(secret)}</code>\n🆔 Sotuvchi: <code>{D.cid(uid)}</code> (TG <code>{uid}</code>) {e(tg.get('first_name', ''))}")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"mkok{mid}"), InlineKeyboardButton(text="❌ Rad etish", callback_data=f"mkno{mid}")]])
    try: await bot.send_message(C.ADMIN_ID, txt, parse_mode="HTML", reply_markup=kb)
    except Exception: logging.exception("mk admin msg")
    return web.json_response({"ok": True, "id": mid})
@dp.callback_query(F.data.regexp(r"^mk(ok|no)\d+$"))
async def mk_decide(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    mid = int(c.data[4:]); okay = c.data[2:4] == "ok"
    x = D.mk_get(mid)
    if x and D.mk_set(mid, ("pending",), "active" if okay else "rejected"):
        await tell(x["seller"], "mk_ok" if okay else "mk_no", title=H.escape(x["title"]))
        try: await c.message.edit_text((c.message.html_text or "") + ("\n\n✅ <b>Tasdiqlandi</b>" if okay else "\n\n❌ <b>Rad etildi</b>"), parse_mode="HTML")
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
        return await c.answer("OK")
    try: await c.message.edit_reply_markup()
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    await c.answer("—")
async def mk_buy_api(r):
    if (f := _mk_forbid()): return f
    uid = r["u"]["id"]
    try: mid = int((await r.json()).get("id"))
    except Exception: return web.json_response({"error": "bad"})
    res, x, get = D.mk_buy(mid, uid, C.MARKET_FEE)
    if res != "ok": return web.json_response({"error": res})
    t = H.escape(x["title"])
    await tell(uid, "mk_bought", title=t, secret=H.escape(D.sec_dec(x["secret"])))
    await tell(x["seller"], "mk_sold", title=t, amt=f"{get:g}", fee=f"{C.MARKET_FEE:g}")
    try: await bot.send_message(C.ADMIN_ID, f"🛍 Akkaunt #{mid} sotildi: {x['price']:g} TJS (komissiya {x['price'] - get:g}). Sotuvchi <code>{D.cid(x['seller'])}</code>, xaridor <code>{D.cid(uid)}</code>", parse_mode="HTML")
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    bal = D.q("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()[0]
    return web.json_response({"ok": True, "secret": D.sec_dec(x["secret"]), "title": x["title"], "balance": bal})
async def mk_cancel_api(r):
    if (f := _mk_forbid()): return f
    try: mid = int((await r.json()).get("id"))
    except Exception: return web.json_response({"error": "bad"})
    return web.json_response({"ok": bool(D.mk_set(mid, ("pending", "active"), "cancelled", r["u"]["id"]))})

# ---------- MIJOZ PROFIL RASMI ----------
AVMAP = {}; AV_DIR = "/tmp/diavex-av"
def av_tok(uid):
    """Telegram ID ni ko'rsatmaydigan yopiq havola (token -> uid xotirada saqlanadi)."""
    t = hmac.new(C.BOT_TOKEN.encode(), f"av{uid}".encode(), hashlib.sha256).hexdigest()[:16]
    AVMAP[t] = uid; return "/av/" + t
async def avatar(r):
    uid = AVMAP.get(r.match_info["t"])
    if not uid: return web.Response(status=404)
    path = os.path.join(AV_DIR, str(uid))
    if not (os.path.exists(path) and time.time() - os.path.getmtime(path) < 6 * 3600):
        data = b""
        try:
            ph = await bot.get_user_profile_photos(uid, limit=1)
            if ph.total_count and ph.photos:
                import io
                buf = io.BytesIO(); sz = ph.photos[0]; await bot.download(sz[min(1, len(sz) - 1)].file_id, destination=buf); data = buf.getvalue()
        except Exception: logging.warning("avatar %s: olib bo'lmadi", uid)
        os.makedirs(AV_DIR, exist_ok=True); open(path, "wb").write(data)
    data = open(path, "rb").read()
    if not data: return web.Response(status=404)
    return web.Response(body=data, content_type="image/jpeg", headers={"Cache-Control": "public, max-age=3600"})

# ---------- ADMIN: MIJOZLAR RO'YXATI VA QULFLASH ----------
async def admin_users(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    q = (r.query.get("q") or "").strip().lower().lstrip("@")[:40]
    flt = r.query.get("flt", ""); sort = r.query.get("sort", "new")
    w, a = [], []
    if q:
        w.append("(lower(u.name) LIKE ? OR lower(u.username) LIKE ? OR CAST(u.id AS TEXT) LIKE ? OR u.phone LIKE ?)"); a += [f"%{q}%"] * 4
    if flt == "blocked": w.append("(u.blocked=1 OR COALESCE(u.frozen_until,0)>?)"); a.append(time.time())
    elif flt == "nophone": w.append("COALESCE(u.phone,'')=''")
    order = {"bal": "u.balance DESC", "spent": "u.spent DESC"}.get(sort, "COALESCE(u.joined,'') DESC, u.rowid DESC")
    rows = D.q("SELECT u.*, (SELECT COUNT(*) FROM orders o WHERE o.uid=u.id AND o.status='done') oc FROM users u " + ("WHERE " + " AND ".join(w) if w else "") + f" ORDER BY {order} LIMIT 300", a).fetchall()
    st = D.q("SELECT COUNT(*) n, COALESCE(SUM(balance),0) bal, COALESCE(SUM(spent),0) sp, COALESCE(SUM(blocked),0) bl, COALESCE(SUM(CASE WHEN COALESCE(phone,'')!='' THEN 1 ELSE 0 END),0) ph FROM users").fetchone()
    users = [{"id": x["id"], "name": x["name"] or "", "username": x["username"] or "", "phone": x["phone"] or "", "balance": round(x["balance"], 2), "spent": round(x["spent"], 2),
              "lang": x["lang"], "blocked": bool(x["blocked"]), "frozen": float(x["frozen_until"] or 0) > time.time(), "joined": to_local(x["joined"]) if x["joined"] else "", "oc": x["oc"], "av": av_tok(x["id"])} for x in rows]
    return web.json_response({"ok": True, "users": users, "shown": len(users), "stats": {"total": st["n"], "balance": round(st["bal"], 2), "spent": round(st["sp"], 2), "blocked": st["bl"], "phones": st["ph"]}})
async def admin_user(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: uid = int(r.query.get("id", ""))
    except ValueError: return web.json_response({"ok": False})
    x = D.q("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not x: return web.json_response({"ok": False})
    bio = full = ""
    try:
        ch = await bot.get_chat(uid); bio = getattr(ch, "bio", "") or ""; full = " ".join(p for p in (ch.first_name, ch.last_name) if p)
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    orders = [{"id": o["id"], "title": o["title"], "price": o["price"], "status": o["status"], "ts": to_local(o["ts"])} for o in D.q("SELECT * FROM orders WHERE uid=? ORDER BY id DESC LIMIT 10", (uid,)).fetchall()]
    tops = [{"id": t["id"], "amount": t["amount"], "status": t["status"], "method": t["method"] or "", "ts": to_local(t["ts"])} for t in D.q("SELECT * FROM topups WHERE uid=? ORDER BY id DESC LIMIT 10", (uid,)).fetchall()]
    tot = D.q("SELECT COALESCE(SUM(amount),0) s FROM topups WHERE uid=? AND status='done'", (uid,)).fetchone()["s"]
    refs = D.q("SELECT COUNT(*) c FROM users WHERE invited_by=?", (uid,)).fetchone()["c"]
    oc = D.q("SELECT COUNT(*) c FROM orders WHERE uid=? AND status='done'", (uid,)).fetchone()["c"]
    inv = D.q("SELECT id, name, username FROM users WHERE id=?", (x["invited_by"],)).fetchone() if x["invited_by"] else None
    return web.json_response({"ok": True, "u": {"id": x["id"], "cid": D.cid(x["id"]), "name": x["name"] or "", "full": full, "username": x["username"] or "", "bio": bio, "phone": x["phone"] or "", "lang": x["lang"],
        "balance": round(x["balance"], 2), "spent": round(x["spent"], 2), "bonus": round(x["bonus"] or 0, 2), "topups_total": round(tot, 2), "refs": refs, "oc": oc, "blocked": bool(x["blocked"]),
        "frozen": float(x["frozen_until"] or 0) > time.time(), "frozen_until": fmt_until(x["frozen_until"]) if float(x["frozen_until"] or 0) > time.time() else "", "frozen_reason": x["frozen_reason"] or "",
        "joined": to_local(x["joined"]) if x["joined"] else "", "invited_by": ({"id": inv["id"], "name": inv["name"] or "", "username": inv["username"] or ""} if inv else None), "av": av_tok(x["id"])},
        "orders": orders, "topups": tops,
        "log": [{"action": g["action"], "detail": g["detail"] or "", "ts": to_local(g["ts"])} for g in D.q("SELECT * FROM adminlog WHERE uid=? ORDER BY id DESC LIMIT 6", (uid,)).fetchall()]})
async def admin_block(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: b = await r.json(); uid = int(b.get("id")); val = 1 if b.get("blocked") else 0
    except Exception: return web.json_response({"ok": False, "msg": "bad"})
    if uid == C.ADMIN_ID: return web.json_response({"ok": False, "msg": "Adminni qulflab bo'lmaydi"})
    if not D.q("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone(): return web.json_response({"ok": False, "msg": "Mijoz topilmadi"})
    D.q("UPDATE users SET blocked=? WHERE id=?", (val, uid))
    return web.json_response({"ok": True, "blocked": bool(val)})

# ---------- ADMIN: 24 SOATGA MUZLATISH va BALANSNI 0 QILISH (faqat admin) ----------
FRZ_REASONS = {"1": "Soxta chek", "2": "Vzlom shubhasi", "3": "Takroriy chek", "4": "Shubhali faollik"}
def adm_log(uid, action, detail): D.q("INSERT INTO adminlog(uid,action,detail) VALUES(?,?,?)", (uid, action, detail))
async def do_freeze(uid, hours, reason):
    until = time.time() + hours * 3600
    D.q("UPDATE users SET frozen_until=?, frozen_reason=? WHERE id=?", (until, reason, uid))
    adm_log(uid, "freeze", f"{hours} soat · {reason}")
    try: await bot.send_message(uid, blk_text(uid), parse_mode="HTML", reply_markup=ReplyKeyboardRemove())
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    return until
def do_unfreeze(uid):
    D.q("UPDATE users SET frozen_until=0, frozen_reason='' WHERE id=?", (uid,)); adm_log(uid, "unfreeze", "")
def do_zero(uid, reason):
    old = float(D.q("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()["balance"] or 0)
    D.q("UPDATE users SET balance=0 WHERE id=?", (uid,))
    adm_log(uid, "zero", f"avval {old:.2f} c. · {reason or '—'}")
    return old
async def _adm_target(r):
    """Faqat admin; mijoz mavjud va admin o'zi emas. -> (uid, body) yoki (None, javob)."""
    if not _admin(r): return None, web.json_response({"error": "forbidden"}, status=403)
    try: b = await r.json(); uid = int(b.get("id"))
    except Exception: return None, web.json_response({"ok": False, "msg": "bad"})
    if uid == C.ADMIN_ID: return None, web.json_response({"ok": False, "msg": "Adminga qo'llab bo'lmaydi"})
    if not D.q("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone(): return None, web.json_response({"ok": False, "msg": "Mijoz topilmadi"})
    return uid, b
async def admin_freeze(r):
    uid, b = await _adm_target(r)
    if uid is None: return b
    if b.get("off"): do_unfreeze(uid); return web.json_response({"ok": True, "frozen": False})
    reason = str(b.get("reason") or "").strip()[:200]
    if len(reason) < 2: return web.json_response({"ok": False, "msg": "Sababni yozing"})
    try: hours = max(1, min(int(b.get("hours") or 24), 720))
    except Exception: hours = 24
    until = await do_freeze(uid, hours, reason)
    return web.json_response({"ok": True, "frozen": True, "until": fmt_until(until), "reason": reason})
async def admin_zero(r):
    uid, b = await _adm_target(r)
    if uid is None: return b
    old = do_zero(uid, str(b.get("reason") or "").strip()[:200])
    return web.json_response({"ok": True, "old": round(old, 2)})

# ---------- ADMIN: BITTA MIJOZGA SHAXSIY XABAR ----------
MSG_HEAD = {"uz": "📩 <b>DIAVEX SHOP'dan xabar</b>", "tg": "📩 <b>Паём аз DIAVEX SHOP</b>", "ru": "📩 <b>Сообщение от DIAVEX SHOP</b>", "en": "📩 <b>Message from DIAVEX SHOP</b>"}
async def admin_message(r):
    uid, b = await _adm_target(r)
    if uid is None: return b
    text = str(b.get("text") or "").strip()
    if not text: return web.json_response({"ok": False, "msg": "Xabar matnini yozing"})
    if len(text) > 3500: return web.json_response({"ok": False, "msg": "Matn juda uzun (3500 belgigacha)"})
    if WA.is_web(uid): return web.json_response({"ok": False, "msg": "Bu mijoz faqat sayt orqali kirgan, bot orqali xabar bormaydi"})
    lang = D.q("SELECT lang FROM users WHERE id=?", (uid,)).fetchone()["lang"]
    try: await bot.send_message(uid, f"{MSG_HEAD.get(lang) or MSG_HEAD['tg']}\n\n{H.escape(text)}", parse_mode="HTML")
    except Exception as e:
        log.warning("shaxsiy xabar yuborilmadi %s: %r", uid, e)
        return web.json_response({"ok": False, "msg": "Yuborilmadi. Mijoz botni bloklagan bo'lishi mumkin"})
    adm_log(uid, "msg", text[:200])
    return web.json_response({"ok": True})

# ---------- PROMOKODLAR ----------
# Mijoz kodni yozadi -> balansga summa qo'shiladi. Admin panelda yaratiladi (kod, summa, necha kishi, necha kun).
PROMO_RE = re.compile(r"^[A-Z0-9_-]{3,32}$")
PROMO_FAILS = {}   # (mijoz id, uid) va ("ip", ip) -> xato urinishlar vaqti (1 soat ichida)
def _pcode(v): return str(v or "").strip().upper()
def _pf_locked(k, lim):
    now = time.time(); v = [x for x in PROMO_FAILS.get(k, []) if now - x < 3600]
    if v: PROMO_FAILS[k] = v
    else: PROMO_FAILS.pop(k, None)
    return len(v) >= lim
def _pf_add(k):
    if len(PROMO_FAILS) > 20000: PROMO_FAILS.clear()
    PROMO_FAILS.setdefault(k, []).append(time.time())
async def promo_api(r):
    uid = r["u"]["id"]; tid = TN.current().id; ip = client_ip(r)
    ku, ki = (tid, uid), ("ip", tid, ip)
    try: d = await r.json(); code = _pcode(d.get("code"))
    except Exception: return web.json_response({"ok": False, "error": "bad"})
    if _pf_locked(ku, 5) or _pf_locked(ki, 25): return web.json_response({"ok": False, "error": "locked"}, status=429)   # 5 xato / soat (mijoz), 25 xato / soat (IP)
    if not PROMO_RE.match(code):
        _pf_add(ku); _pf_add(ki); return web.json_response({"ok": False, "error": "notfound"})
    st, amt = D.promo_redeem(uid, code)
    if st == "off": st = "notfound"   # o'chirilgan kod mavjudligini bildirmaymiz
    if st == "notfound":
        _pf_add(ku); _pf_add(ki); return web.json_response({"ok": False, "error": "notfound"})
    if st != "ok": return web.json_response({"ok": False, "error": st})
    bal = D.q("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()["balance"]
    return web.json_response({"ok": True, "amount": round(amt, 2), "balance": round(bal, 2)})
def _pdate(ts): return time.strftime("%d.%m.%Y %H:%M", time.gmtime(float(ts) + C.TZ_HOURS * 3600)) if ts else ""
def _promo_item(p):
    return {"id": p["id"], "code": p["code"], "amount": p["amount"], "max": p["max_uses"], "used": p["used"], "active": bool(p["active"]),
            "expired": bool(p["expires"] and time.time() > p["expires"]), "expires": _pdate(p["expires"])}
async def adm_promos(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    return web.json_response({"ok": True, "items": [_promo_item(p) for p in D.promo_list()]})
async def adm_promo_create(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: d = await r.json()
    except Exception: return web.json_response({"ok": False, "msg": "Noto'g'ri so'rov"})
    code = _pcode(d.get("code"))
    if not code:
        import secrets as _sec; code = "".join(_sec.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))   # 0/O, 1/I chalkashmasin
    if not PROMO_RE.match(code): return web.json_response({"ok": False, "msg": "Kod: 3-32 belgi, faqat A-Z, 0-9, _ va -"})
    try: amount = round(float(d.get("amount")), 2); mx = int(d.get("max")); days = int(d.get("days") or 0)
    except (TypeError, ValueError): return web.json_response({"ok": False, "msg": "Summa va soni raqam bo'lishi kerak"})
    if not (math.isfinite(amount) and 0.01 <= amount <= 100000): return web.json_response({"ok": False, "msg": "Summa 0.01 dan 100000 gacha bo'lsin"})
    if not 1 <= mx <= 1000000: return web.json_response({"ok": False, "msg": "Necha kishi ishlata oladi: 1 dan 1 000 000 gacha"})
    if not 0 <= days <= 3650: return web.json_response({"ok": False, "msg": "Muddat: 0 (cheksiz) dan 3650 kungacha"})
    pid = D.promo_create(code, amount, mx, time.time() + days * 86400 if days else None)
    if pid is None: return web.json_response({"ok": False, "msg": "Bunday kod allaqachon bor"})
    return web.json_response({"ok": True, "id": pid, "code": code})
async def adm_promo_toggle(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: d = await r.json(); pid = int(d.get("id"))
    except Exception: return web.json_response({"ok": False})
    return web.json_response({"ok": bool(D.promo_toggle(pid, bool(d.get("active"))))})
async def adm_promo_delete(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: d = await r.json(); pid = int(d.get("id"))
    except Exception: return web.json_response({"ok": False})
    return web.json_response({"ok": bool(D.promo_delete(pid))})
async def adm_promo_users(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: pid = int(r.query.get("id"))
    except (TypeError, ValueError): return web.json_response({"ok": False})
    return web.json_response({"ok": True, "items": [{"uid": x["uid"], "name": x["name"] or "", "username": x["username"] or "", "amount": x["amount"], "date": _pdate(x["ts"])} for x in D.promo_users(pid)]})

# ---------- ADMIN PANEL: STATISTIKA ----------
# ---------- ADMIN: to'ldirishlar ro'yxati + takroriylarni topish ----------
async def admin_topups(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    d = r.query.get("d", "today"); q = (r.query.get("q") or "").strip().lower()[:40]
    tz = timezone(timedelta(hours=C.TZ_HOURS)); t0 = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0)
    lo, hi = {"today": (t0, None), "yesterday": (t0 - timedelta(days=1), t0), "7": (t0 - timedelta(days=6), None), "30": (t0 - timedelta(days=29), None)}.get(d, (t0, None))
    f = lambda x: x.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    sql, args = "SELECT t.*, u.name n FROM topups t LEFT JOIN users u ON u.id=t.uid WHERE t.ts>=?", [f(lo)]
    if hi: sql += " AND t.ts<?"; args.append(f(hi))
    rows = D.q(sql + " ORDER BY t.id DESC LIMIT 600", args).fetchall()
    grp = {}
    for x in rows:
        if x["status"] == "done": grp.setdefault((x["uid"], round(x["amount"], 2)), []).append(x)
    dup = {}
    for g in grp.values():
        if len(g) < 2: continue
        ts = sorted(datetime.strptime(x["ts"], "%Y-%m-%d %H:%M:%S") for x in g)
        gap = min((b - a).total_seconds() for a, b in zip(ts, ts[1:])) / 60
        for x in g: dup[x["id"]] = round(gap, 1)
    items = []
    for x in rows:
        cid = D.cid(x["uid"]); nm = x["n"] or ""
        if q and q not in str(cid) and q not in str(x["uid"]) and q not in nm.lower(): continue
        items.append({"id": x["id"], "cid": cid, "uid": x["uid"], "name": nm, "amount": x["amount"], "status": x["status"], "method": x["method"] or "",
                      "ts": to_local(x["ts"]), "dup": x["id"] in dup, "gap": dup.get(x["id"])})
    done = [i for i in items if i["status"] == "done"]
    return web.json_response({"ok": True, "items": items, "n": len(done), "sum": round(sum(i["amount"] for i in done), 2), "dups": sum(1 for i in done if i["dup"])})

async def admin_stats(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    pr = r.query.get("period", "7")
    days = None if pr == "all" else max(1, min(int(pr), 3650)) if (pr.isascii() and pr.isdigit()) else 7
    w, wa = ("AND ts > datetime('now', ?)", (f"-{days} days",)) if days else ("", ())   # sana siljishi parametr sifatida uzatiladi
    chart_days = days if (days and days <= 60) else 30
    off = f"{C.TZ_HOURS * 60:+.0f} minutes"   # baza vaqti UTC: kun chegarasi Dushanbe (TZ_HOURS) bo'yicha hisoblanadi
    rowsd = D.q("SELECT date(ts, ?) d, COALESCE(SUM(price),0) s, COUNT(*) c FROM orders WHERE status='done' AND ts > datetime('now', ?) GROUP BY date(ts, ?)", (off, f"-{chart_days + 1} days", off)).fetchall()
    dmap = {x["d"]: x for x in rowsd}
    chart = []
    for i in range(chart_days - 1, -1, -1):
        dd = (datetime.now(timezone(timedelta(hours=C.TZ_HOURS))) - timedelta(days=i)).strftime("%Y-%m-%d")
        x = dmap.get(dd); chart.append({"d": dd[5:], "s": round(x["s"], 2) if x else 0, "c": x["c"] if x else 0})
    per = D.q(f"SELECT COUNT(*) c, COALESCE(SUM(price),0) s FROM orders WHERE status='done' {w}", wa).fetchone()
    allt = D.q("SELECT COUNT(*) c, COALESCE(SUM(price),0) s FROM orders WHERE status='done'").fetchone()
    today = D.q("SELECT COUNT(*) c, COALESCE(SUM(price),0) s FROM orders WHERE status='done' AND date(ts, ?)=date('now', ?)", (off, off)).fetchone()
    topup_s = D.q(f"SELECT COALESCE(SUM(amount),0) s FROM topups WHERE status='done' {w}", wa).fetchone()["s"]
    pend_o = D.q("SELECT COUNT(*) c FROM orders WHERE status IN ('pending','processing')").fetchone()["c"]
    pend_t = D.q("SELECT COUNT(*) c FROM topups WHERE status='pending'").fetchone()["c"]
    u_tot = D.q("SELECT COUNT(*) c FROM users").fetchone()["c"]
    u_new = (D.q("SELECT COUNT(*) c FROM users WHERE joined > datetime('now', ?)", (f"-{days} days",)) if days else D.q("SELECT COUNT(*) c FROM users WHERE joined > ''")).fetchone()["c"]
    topg = D.q(f"SELECT game, COUNT(*) c, COALESCE(SUM(price),0) s FROM orders WHERE status='done' AND game!='' {w} GROUP BY game ORDER BY s DESC LIMIT 5", wa).fetchall()
    return web.json_response({"ok": True,
        "period_days": days, "period": {"orders": per["c"], "revenue": round(per["s"], 2), "topups": round(topup_s, 2)},
        "today": {"orders": today["c"], "revenue": round(today["s"], 2)}, "all_time": {"orders": allt["c"], "revenue": round(allt["s"], 2)},
        "pending_orders": pend_o, "pending_topups": pend_t, "users": {"total": u_tot, "new": u_new}, "chart": chart,
        "top_games": [{"name": x["game"] or "—", "orders": x["c"], "revenue": round(x["s"], 2)} for x in topg]})

# ---------- EXCEL EKSPORT (buyurtmalar) ----------
def build_orders_xlsx(days=None):
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill
    from openpyxl.utils import get_column_letter
    w, wa = ("WHERE o.ts > datetime('now', ?)", (f"-{int(days)} days",)) if days else ("", ())
    rows = D.q(f"SELECT o.*, u.name uname, u.username uuser, u.phone uphone FROM orders o LEFT JOIN users u ON u.id=o.uid {w} ORDER BY o.id DESC", wa).fetchall()
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Buyurtmalar"
    head = ["ID", "Sana", "Mijoz", "Username", "Telefon", "Telegram ID", "O'yin", "Mahsulot", "Narx (c.)", "Holat"]
    ws.append(head)
    for c in range(1, len(head) + 1):
        cell = ws.cell(row=1, column=c); cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor="4F46E5"); cell.alignment = Alignment(horizontal="center")
    stl = {"done": "Bajarildi", "pending": "Kutilmoqda", "processing": "Jarayonda", "cancelled": "Bekor qilindi", "rejected": "Rad etildi", "expired": "Muddati o'tgan"}
    total = 0.0
    for o in rows:
        ws.append([o["id"], to_local(o["ts"]), o["uname"] or "", ("@" + o["uuser"]) if o["uuser"] else "", o["uphone"] or "", o["uid"],
                   o["game"] or "", o["item"] or o["title"], round(o["price"], 2), stl.get(o["status"], o["status"])])
        if o["status"] == "done": total += o["price"]
    for i, h in enumerate(head, 1): ws.column_dimensions[get_column_letter(i)].width = max(12, len(h) + 4)
    ws.freeze_panes = "A2"
    buf = io.BytesIO(); wb.save(buf); buf.seek(0)
    return buf.getvalue(), len(rows), total
async def admin_export(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: b = await r.json()
    except Exception: b = {}
    pr = str(b.get("period", "7"))
    days = None if pr == "all" else max(1, min(int(pr), 3650)) if (pr.isascii() and pr.isdigit()) else 7
    try: data, n, total = build_orders_xlsx(days)
    except Exception:
        logging.exception("excel export"); return web.json_response({"ok": False, "msg": "Excel yaratishda xato"})
    fname = f"buyurtmalar_{'hammasi' if days is None else str(days)+'kun'}_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    try: await bot.send_document(C.ADMIN_ID, BufferedInputFile(data, fname), caption=f"📊 Eksport: {n} ta buyurtma, bajarilganlar jami {total:.2f} TJS")
    except Exception:
        logging.exception("send export"); return web.json_response({"ok": False, "msg": "Botga yuborishda xato"})
    return web.json_response({"ok": True})
async def xls_worker():
    """Har Dushanba ertalab adminning shaxsiy chatiga o'tgan 7 kunlik hisobotni avtomatik yuboradi."""
    while True:
        now = datetime.now(timezone(timedelta(hours=C.TZ_HOURS))); ahead = (7 - now.weekday()) % 7   # TZ_HOURS bo'yicha (server UTC bo'lsa ham Dushanbe vaqti bilan 9:00)
        if ahead == 0 and now.hour >= 9: ahead = 7
        nxt = now.replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=ahead)
        await asyncio.sleep(max(60, (nxt - now).total_seconds()))
        for t in TN.active():
            try:
                async with TN.use(t):
                    data, n, total = build_orders_xlsx(7)
                    fname = f"haftalik_hisobot_{datetime.now().strftime('%Y%m%d')}.xlsx"
                    await bot.send_document(C.ADMIN_ID, BufferedInputFile(data, fname),
                                             caption=f"📊 <b>Haftalik hisobot</b>\n🧾 Bajarilgan buyurtmalar: {n}\n💰 Jami: {total:.2f} TJS", parse_mode="HTML")
            except Exception: logging.exception("xls_worker t%s", t.id)
@dp.message(Command("excel"))
async def excel_cmd(m: Message, command: CommandObject):
    if m.from_user.id != C.ADMIN_ID: return
    arg = (command.args or "7").strip()
    days = None if arg == "all" else int(arg) if (arg.isascii() and arg.isdigit()) else 7
    try:
        data, n, total = build_orders_xlsx(days)
        fname = f"buyurtmalar_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        await bot.send_document(m.chat.id, BufferedInputFile(data, fname), caption=f"📊 {n} ta buyurtma, jami {total:.2f} c.")
    except Exception as e: await m.answer(f"❌ Xato: {H.escape(repr(e))[:300]}")

# ---------- SHUBHALI FAOLIYAT (avtomatik aniqlash) ----------
SUS_NEW_HOURS = 24          # "yangi mijoz" hisoblanadigan muddat
SUS_ORDER_AMOUNT = 150      # yangi mijoz uchun shubhali hisoblanadigan bitta buyurtma narxi (TJS)
SUS_TOPUP_AMOUNT = 300      # yangi mijoz uchun shubhali hisoblanadigan bitta to'ldirish summasi (TJS)
SUS_ORDER_BURST = (5, 600)  # 10 daqiqada shuncha buyurtma bo'lsa shubhali
SUS_TOPUP_BURST = (4, 3600) # 1 soatda shuncha to'lov so'rovi bo'lsa shubhali
def _acc_age_h(u):
    try: return (datetime.now() - datetime.strptime(u["joined"], "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600
    except Exception: return 999
async def notify_alert(uid, reason):
    try: u = D.user(uid)
    except Exception: u = None
    name = (u["name"] if u else "") or "—"; uname = ("@" + u["username"]) if (u and u["username"]) else "—"
    txt = f"🚨 <b>Shubhali faoliyat</b>\n👤 {H.escape(name)} ({H.escape(uname)})\n🆔 <code>{D.cid(uid)}</code> (TG <code>{uid}</code>)\n⚠️ {H.escape(reason)}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="👤 Profil", callback_data=f"susr{uid}"), InlineKeyboardButton(text="🔒 Qulflash", callback_data=f"susb{uid}")]])
    try: await bot.send_message(C.ADMIN_ID, txt, parse_mode="HTML", reply_markup=kb)
    except Exception: logging.exception("notify_alert")
async def check_sus_order(uid, price):
    try:
        u = D.user(uid); reasons = []
        if _acc_age_h(u) < SUS_NEW_HOURS and price >= SUS_ORDER_AMOUNT:
            reasons.append(f"Yangi mijoz ({_acc_age_h(u):.1f} soat oldin ro'yxatdan o'tgan), {price:.2f} c. lik buyurtma berdi")
        n, win = SUS_ORDER_BURST
        cnt = D.q("SELECT COUNT(*) c FROM orders WHERE uid=? AND ts > datetime('now', ?)", (uid, f"-{int(win)} seconds")).fetchone()["c"]
        if cnt >= n: reasons.append(f"{win // 60} daqiqa ichida {cnt} ta buyurtma berdi")
        for r in reasons: D.alert_add(uid, "order", r); await notify_alert(uid, r)
    except Exception: logging.exception("check_sus_order")
async def check_sus_topup(uid, amount):
    try:
        u = D.user(uid); reasons = []
        if _acc_age_h(u) < SUS_NEW_HOURS and amount >= SUS_TOPUP_AMOUNT:
            reasons.append(f"Yangi mijoz ({_acc_age_h(u):.1f} soat oldin ro'yxatdan o'tgan), {amount:.2f} c. lik to'ldirish so'radi")
        n, win = SUS_TOPUP_BURST
        cnt = D.q("SELECT COUNT(*) c FROM topups WHERE uid=? AND ts > datetime('now', ?)", (uid, f"-{int(win)} seconds")).fetchone()["c"]
        if cnt >= n: reasons.append(f"{win // 60} daqiqa ichida {cnt} marta to'ldirish so'rovi yubordi")
        for r in reasons: D.alert_add(uid, "topup", r); await notify_alert(uid, r)
    except Exception: logging.exception("check_sus_topup")
@dp.callback_query(F.data.regexp(r"^sus[rb]\d+$"))
async def sus_decide(c: CallbackQuery):
    if c.from_user.id != C.ADMIN_ID: return await c.answer()
    uid = int(c.data[4:])
    if c.data.startswith("susb"):
        D.q("UPDATE users SET blocked=1 WHERE id=?", (uid,))
        await c.answer("🔒 Qulflandi", show_alert=True)
        try: await c.message.edit_reply_markup(reply_markup=None)
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    else:
        u = D.user(uid)
        await c.message.reply(f"👤 {H.escape(u['name'] or '—')} | {('@' + H.escape(u['username'])) if u['username'] else '—'} | ID: <code>{uid}</code>\n"
                               f"💰 Balans: {u['balance']:.2f} c. | 📞 {H.escape(u['phone'] or '—')}", parse_mode="HTML")
        await c.answer()

# ---------- ADMIN PANEL: SHUBHALI FAOLIYAT RO'YXATI ----------
async def admin_alerts(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    rows = D.alerts_list(100, r.query.get("unseen") == "1")
    out = []
    for a in rows:
        u = D.q("SELECT name, username, blocked FROM users WHERE id=?", (a["uid"],)).fetchone()
        out.append({"id": a["id"], "uid": a["uid"], "name": (u["name"] if u else "") or "", "username": (u["username"] if u else "") or "",
                    "blocked": bool(u["blocked"]) if u else False, "detail": a["detail"], "ts": to_local(a["ts"]), "seen": bool(a["seen"])})
    return web.json_response({"ok": True, "alerts": out, "unseen": D.alerts_count_unseen()})
async def admin_alert_seen(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: aid = int((await r.json()).get("id"))
    except Exception: return web.json_response({"ok": False})
    D.alerts_mark_seen(aid); return web.json_response({"ok": True})

# ---------- ADMIN PANEL: HAMMAGA XABAR (BROADCAST) ----------
BCAST = {"running": False, "sent": 0, "failed": 0, "total": 0}
async def run_broadcast(text, uids):
    uids = [x for x in uids if not WA.is_web(x)]
    BCAST.update(running=True, sent=0, failed=0, total=len(uids))
    for i, uid in enumerate(uids):
        try:
            await bot.send_message(uid, text, parse_mode="HTML"); BCAST["sent"] += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 0.5)
            try: await bot.send_message(uid, text, parse_mode="HTML"); BCAST["sent"] += 1
            except Exception: BCAST["failed"] += 1
        except Exception: BCAST["failed"] += 1   # bot bloklangan, akkaunt o'chirilgan va h.k.
        if (i + 1) % 25 == 0: await asyncio.sleep(1.05)   # Telegram tezlik chegarasidan o'tmaslik uchun
    BCAST["running"] = False
    try: await bot.send_message(C.ADMIN_ID, f"📢 Xabar yuborish tugadi.\n✅ Yetib bordi: {BCAST['sent']}\n❌ Yetmadi: {BCAST['failed']}")
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
async def admin_broadcast(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: b = await r.json()
    except Exception: b = {}
    text = str(b.get("text", "")).strip()
    if not text: return web.json_response({"ok": False, "msg": "Matn bo'sh bo'lmasin"})
    if len(text) > 4000: return web.json_response({"ok": False, "msg": "Matn juda uzun (4000 belgidan kam bo'lsin)"})
    if b.get("test"):
        try: await bot.send_message(C.ADMIN_ID, text, parse_mode="HTML"); return web.json_response({"ok": True, "test": True})
        except Exception as e: return web.json_response({"ok": False, "msg": f"Yuborilmadi (HTML xato bo'lishi mumkin): {str(e)[:200]}"})
    if BCAST["running"]: return web.json_response({"ok": False, "msg": "Hozir boshqa xabar yuborilmoqda, tugashini kuting"})
    uids = [x["id"] for x in D.q("SELECT id FROM users" + ("" if b.get("include_blocked") else " WHERE blocked=0")).fetchall()]
    if not uids: return web.json_response({"ok": False, "msg": "Mijoz topilmadi"})
    t = asyncio.create_task(run_broadcast(text, uids)); TASKS.add(t); t.add_done_callback(TASKS.discard)
    return web.json_response({"ok": True, "total": len(uids)})
async def admin_broadcast_status(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    return web.json_response({"ok": True, **BCAST})
async def reviews(r):
    rows = D.q("SELECT r.oid, r.stars, r.text, r.reply, r.ts, o.game, o.item, o.title, u.name, u.id uid FROM ratings r JOIN orders o ON o.id=r.oid JOIN users u ON u.id=r.uid WHERE COALESCE(r.hid,0)=0 ORDER BY r.oid DESC LIMIT 300").fetchall()
    dt = lambda s: f"{s[8:10]}.{s[5:7]}.{s[:4]}" if s else ""
    items = [{"id": x["oid"], "name": (x["name"] or "?")[:20], "stars": x["stars"], "game": x["game"] or "", "item": x["item"] or x["title"], "text": x["text"] or "", "reply": x["reply"] or "", "date": dt(x["ts"]), "av": av_tok(x["uid"])} for x in rows]
    return web.json_response({**rstats(), "items": items})
async def admin_review_delete(r):
    if not _admin(r): return web.json_response({"error": "forbidden"}, status=403)
    try: oid = int((await r.json()).get("id") or 0)
    except Exception: oid = 0
    n = D.q("UPDATE ratings SET hid=1 WHERE oid=?", (oid,)).rowcount   # yashiriladi (qayta baholab bo'lmasligi uchun qator saqlanadi)
    return web.json_response({"ok": bool(n)})
def _top_name(n):
    w = (n or "").strip().split()
    n = w[0] if w else "?"
    if not C.TOP_MASK: return n[:20]
    return (n[:2] if len(n) > 2 else n[:1]) + "***"
async def top_api(r):
    kind = r.query.get("kind", "donors"); cut = {"week": "-7 days", "month": "-30 days"}.get(r.query.get("period", "week"))
    a = (cut,) if cut else ()
    if kind == "topups":
        w = "AND f.ts >= datetime('now', ?)" if cut else ""
        rows = D.q(f"SELECT u.id uid, u.name, SUM(f.amount) s FROM fin f JOIN users u ON u.id=f.uid WHERE f.title='Top up' {w} GROUP BY f.uid ORDER BY s DESC LIMIT 20", a)
    else:
        w = "AND o.ts >= datetime('now', ?)" if cut else ""
        rows = D.q(f"SELECT u.id uid, u.name, SUM(o.price) s FROM orders o JOIN users u ON u.id=o.uid WHERE o.status!='cancelled' {w} GROUP BY o.uid ORDER BY s DESC LIMIT 20", a)
    return web.json_response({"items": [{"name": _top_name(x["name"]), "total": round(x["s"] or 0, 2), "av": av_tok(x["uid"])} for x in rows]})
async def history(r):
    uid = r["u"]["id"]
    def f(x):   # bazada vaqt UTC: mijozga mahalliy vaqtda (TZ_HOURS) ko'rsatamiz
        try: return (datetime.strptime(str(x)[:19], "%Y-%m-%d %H:%M:%S") + timedelta(hours=C.TZ_HOURS)).strftime("%d.%m.%Y %H:%M")
        except ValueError: return str(x or "")
    o = [{"id": x["id"], "title": x["title"], "price": x["price"], "status": x["status"], "date": f(x["ts"]), "game": x["game"] or "", "item": x["item"] or "", "pid": str(x["pid"] or ""), "nick": x["nick"] or ""} for x in D.q("SELECT * FROM orders WHERE uid=? ORDER BY id DESC LIMIT 50", (uid,))]
    n = [{"title": x["title"], "amount": x["amount"], "date": f(x["ts"])} for x in D.q("SELECT * FROM fin WHERE uid=? ORDER BY id DESC LIMIT 50", (uid,))]
    return web.json_response({"orders": o, "fin": n, "ids": _saved_payload(uid)})

async def admin_info_save(r):
    if not _admin(r) or TN.current().id: return web.json_response({"error": "forbidden"}, status=403)
    d = await r.json(); gid = str(d.get("game") or "")
    if not any(x["id"] == gid and x.get("infoblocks") for x in C.CATALOG["games"]): return web.json_response({"error": "bad", "msg": "Bu o'yinda rasm/tavsif yo'q"})
    old = {b["pos"]: D.info_img(gid, b["pos"]) for b in D.info_get(gid)}; out = []
    for b in (d.get("blocks") or [])[:8]:
        txt = str(b.get("txt") or "")[:2000].strip(); img = str(b.get("img") or ""); blob = None
        if img.startswith("data:image/"):
            try: raw = base64.b64decode(img.split(",", 1)[1])
            except Exception: raw = b""
            if not raw or len(raw) > 1_500_000 or not (raw[:3] == b"\xff\xd8\xff" or raw[:4] == b"\x89PNG" or raw[:4] == b"RIFF"):
                return web.json_response({"error": "bad", "msg": "Rasm noto'g'ri yoki juda katta"})
            blob = raw
        elif img.startswith("keep:"):
            try: blob = (old.get(int(img[5:])) or (None,))[0]
            except Exception: blob = None
        if blob or txt: out.append((txt, blob))
    D.info_set(gid, out)
    return web.json_response({"ok": True})
async def info_img(r):
    try: row = owner(D.info_img)(r.match_info["g"], int(r.match_info["p"]))
    except Exception: return web.Response(status=404)
    if not row or not row[0]: return web.Response(status=404)
    b = row[0]; ct = "image/jpeg" if b[:3] == b"\xff\xd8\xff" else "image/png" if b[:4] == b"\x89PNG" else "image/webp"
    return web.Response(body=b, content_type=ct, headers={"Cache-Control": "public, max-age=31536000, immutable"})
_ST = {}
_CT = {".js": "application/javascript", ".css": "text/css", ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg"}
def _static(f):
    """Statik fayl: xotirada saqlanadi, matn fayllar oldindan gzip qilinadi, ETag bilan 304 qaytadi.
    URL da ?v=... bo'lsa brauzer 1 yil keshlaydi (fayl o'zgarsa index.html dagi v raqamini oshiring)."""
    p = os.path.join(HERE, f); ext = os.path.splitext(f)[1]; ct = _CT.get(ext, "application/octet-stream"); text = ext in (".js", ".css", ".json")
    async def h(r):
        try: mt = os.stat(p).st_mtime_ns
        except OSError: return web.Response(status=404)
        e = _ST.get(f)
        if not e or e[0] != mt:
            with open(p, "rb") as fh: raw = fh.read()
            e = _ST[f] = (mt, raw, gzip.compress(raw, 9, mtime=0) if text and len(raw) > 600 else None, '"%x-%x"' % (mt, len(raw)))
        _, raw, gz, et = e
        hd = {"ETag": et, "Vary": "Accept-Encoding", "Cache-Control": "public, max-age=31536000, immutable" if "v" in r.query else ("no-cache" if text else "public, max-age=86400")}
        if r.headers.get("If-None-Match") == et: return web.Response(status=304, headers=hd)
        body = raw
        if gz and "gzip" in r.headers.get("Accept-Encoding", ""): hd["Content-Encoding"] = "gzip"; body = gz
        return web.Response(body=body, content_type=ct, charset="utf-8" if text else None, headers=hd)
    return h
def _img(path):
    async def h(r):
        p = path
        if not os.path.exists(p) and p.endswith(".webp"): p = p[:-5] + ".png"   # .webp hali yuklanmagan bo'lsa — eski .png
        if not os.path.exists(p): return web.Response(status=404)
        return web.FileResponse(p, headers={"Cache-Control": "public, max-age=604800"})
    return h
def _regimg(app, i):
    app.router.add_get("/" + i + ".png", _img(os.path.join(HERE, i + ".png")))
    app.router.add_get("/" + i + ".webp", _img(os.path.join(HERE, i + ".webp")))
async def webhook(r):
    """Mijoz botlari uchun Telegram webhook: /wh/<mijoz_id>/<maxfiy>. Har bir yangilanish shu mijoz kontekstida bajariladi."""
    t = TN.get(r.match_info["tid"]) if r.match_info["tid"].isdigit() else None
    if not t or t.id == 0 or t.status != "active": return web.Response(status=404)
    sec = t.secret.encode()   # bytes bilan solishtiriladi: ASCII bo'lmagan belgili so'rov TypeError (500) bermasin
    if not (hmac.compare_digest(r.match_info["sec"].encode(), sec) and hmac.compare_digest(r.headers.get("X-Telegram-Bot-Api-Secret-Token", "").encode(), sec)):
        return web.Response(status=403)
    try: data = await r.json()
    except Exception: return web.Response(status=400)
    tk = asyncio.create_task(_feed(t, data)); TASKS.add(tk); tk.add_done_callback(TASKS.discard)
    return web.Response(text="ok")
async def _feed(t, data):
    async with TN.use(t):
        try:
            b = bot_of(t)
            await dp.feed_update(b, Update.model_validate(data, context={"bot": b}))
        except Exception: logging.exception("webhook update (mijoz %s)", t.id)
def public_base():
    return (os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL") or C._BASE["MINIAPP_URL"] or "").strip().rstrip("/")
# ---------- "/" menyusi: har kim faqat o'ziga ruxsat etilgan buyruqlarni ko'radi ----------
CMD_USER = {
    "tg": ["Оғоз", "Иваз кардани забон", "Дастгирӣ", "Бекор кардан"],
    "ru": ["Запустить", "Сменить язык", "Поддержка", "Отмена"],
    "uz": ["Boshlash", "Tilni almashtirish", "Yordam", "Bekor qilish"],
    "en": ["Start", "Change language", "Support", "Cancel"],
}
CMD_ADMIN = [("pending", "Kutilayotgan buyurtma va to'lovlar"), ("support", "Mijozlar murojaatlari"), ("start", "Do'konni ochish"),
             ("excel", "Excel hisobot"), ("backup", "Baza zaxirasi"), ("chtest", "Kanalni tekshirish"), ("lang", "Tilni almashtirish"), ("cancel", "Bekor qilish")]
CMD_DX = [("dxpause", "Avtoni to'xtatish"), ("dxresume", "Avtoni yoqish"), ("dxsync", "Katalogni yangilash"), ("dxauto", "Avto sozlash"),
          ("dximport", "Mahsulot import"), ("dxcats", "Toifalar"), ("dxcat", "Toifani biriktirish"), ("dxfind", "Mahsulot qidirish"),
          ("dxset", "Mahsulotni bog'lash"), ("dxids", "Mahsulot ID lari"), ("dxraw", "Xom ma'lumot"), ("dxico", "Belgi qo'yish"), ("dxicons", "Belgilar")]
CMD_SUPER = [("ofis", "Ofis holati"), ("tn", "Mijoz botlar ro'yxati"), ("tnpause", "To'xtatish: ID"), ("tnresume", "Yoqish: ID"),
             ("tnfund", "Balans: ID summa"), ("tnmarkup", "Ustama: ID foiz"), ("tnmargin", "Standart ustama: foiz"), ("azlist", "Ta'minotchi ro'yxati")]
async def set_commands(t):
    try:
        async with TN.use(t):
            b = bot_of(t); mk = lambda L: [BotCommand(command=c, description=d) for c, d in L]
            for code, names in CMD_USER.items():
                cmds = mk(zip(("start", "lang", "support", "cancel"), names))
                await b.set_my_commands(cmds, scope=BotCommandScopeAllPrivateChats(), language_code=None if code == "tg" else code)
            adm = CMD_ADMIN + (CMD_DX if DX.enabled() else []) + (CMD_SUPER if t.id == 0 else [])
            await b.set_my_commands(mk(adm), scope=BotCommandScopeChat(chat_id=C.ADMIN_ID))
            office_id = getattr(C, "OFFICE_CHAT_ID", 0)
            if t.id == 0 and office_id:   # Ofis guruhi: faqat adminning o'ziga ko'rinadi
                await b.set_my_commands(mk([x for x in adm if x[0] in ("pending", "ofis", "dxpause", "dxresume")]), scope=BotCommandScopeChatMember(chat_id=office_id, user_id=C.ADMIN_ID))
    except Exception: logging.exception("set_commands t%s", t.id)
async def set_webhook(t):
    """Mijoz botiga webhook o'rnatadi. True/False."""
    base = public_base()
    if not base.startswith("https://"): logging.error("webhook: PUBLIC_URL yoki MINIAPP_URL (https) kerak"); return False
    try:
        await bot_of(t).set_webhook(f"{base}/wh/{t.id}/{t.secret}", secret_token=t.secret, allowed_updates=["message", "callback_query", "edited_message"], drop_pending_updates=False)
        await set_commands(t)
        return True
    except Exception: logging.exception("set_webhook t%s", t.id); return False
async def tenants_boot():
    """Server ishga tushganda barcha faol mijozlarning webhook'ini tiklaydi."""
    for t in TN.active():
        if t.id == 0:
            await set_commands(t); continue
        try:
            async with TN.use(t):
                D.conn(t.id)   # baza yaratiladi (kerak bo'lsa zaxiradan tiklanadi)
                await set_webhook(t)
        except Exception: logging.exception("tenants_boot t%s", t.id)

async def healthz(request):
    return web.Response(text="ok")
async def keepalive():
    """Render bepul tarifi 15 daqiqa so'rovsiz qolsa uxlaydi (keyin sayt 30-60 soniya ochilmaydi).
    Har 10 daqiqada o'zimizga so'rov yuborib uyg'oq turamiz. O'chirish: KEEPALIVE=0."""
    url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
    if not url or os.getenv("KEEPALIVE", "1") == "0": return
    import aiohttp
    while True:
        await asyncio.sleep(600)
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
                async with s.get(url + "/healthz") as r: await r.read()
        except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
async def main():
    try:
        if not cfg_rate(): log.warning("USD_TJS yozilmagan: Donatix narxlari chiqmaydi")
    except Exception as _e: log.warning("kurs tekshiruvi: %r", _e)
    app = web.Application(middlewares=[mw], client_max_size=8 * 1024 * 1024)
    app.on_response_prepare.append(_sec)
    app.add_routes([web.get("/api/catalog", catalog), web.get("/api/me", me), web.get("/api/notes", notes_api), web.post("/api/notes/seen", notes_seen_api), web.get("/api/saved", saved_api), web.post("/api/saved/del", saved_del),
                    web.get("/api/mk/list", mk_list), web.get("/api/mk/mine", mk_mine_api), web.post("/api/mk/new", mk_new), web.post("/api/mk/buy", mk_buy_api), web.post("/api/mk/cancel", mk_cancel_api), web.get("/mkimg/{id}/{n}", mkimg),
                    web.get("/api/tickets", tk_list_api), web.get("/api/ticket", tk_get_api), web.post("/api/ticket/new", tk_new_api), web.post("/api/ticket/send", tk_send_api), web.post("/api/ticket/voice", tk_voice_send), web.post("/api/admin/ticket/voice", tk_voice_send), web.get("/api/ticket/audio", tk_audio),
                    web.get("/api/admin/tickets", adm_tk_list), web.get("/api/admin/ticket", adm_tk_get), web.post("/api/admin/ticket/reply", adm_tk_reply), web.post("/api/admin/ticket/close", adm_tk_close), web.post("/api/lang", lang), web.post("/api/order", order),
                    web.post("/api/topup", topup), web.post("/api/receipt", receipt_api), web.post("/api/promo", promo_api), web.get("/api/admin/promos", adm_promos), web.post("/api/admin/promo/create", adm_promo_create), web.post("/api/admin/promo/toggle", adm_promo_toggle), web.post("/api/admin/promo/delete", adm_promo_delete), web.get("/api/admin/promo/users", adm_promo_users), web.get("/api/history", history), web.get("/api/top", top_api), web.get("/api/checkid", checkid), web.get("/api/admin/games", admin_games), web.get("/api/admin/users", admin_users), web.get("/api/admin/user", admin_user), web.post("/api/admin/block", admin_block), web.post("/api/admin/freeze", admin_freeze), web.post("/api/admin/zero", admin_zero),
                    web.get("/api/admin/stats", admin_stats), web.get("/api/admin/topups", admin_topups), web.post("/api/admin/export", admin_export),
                    web.get("/api/admin/alerts", admin_alerts), web.post("/api/admin/alerts/seen", admin_alert_seen),
                    web.post("/api/admin/broadcast", admin_broadcast), web.post("/api/admin/message", admin_message), web.post("/api/admin/review/delete", admin_review_delete), web.get("/api/admin/broadcast/status", admin_broadcast_status), web.get("/api/admin/game", admin_game_api), web.post("/api/admin/save", admin_save), web.post("/api/admin/info", admin_info_save), web.get("/gi/{g}/{p}", info_img), web.get("/api/reviews", reviews), web.route("OPTIONS", "/{p:.*}", lambda r: web.Response()),
                    web.get("/", lambda r: web.FileResponse(os.path.join(HERE, "index.html")))])
    WA.init(_rl, client_ip, bot); app.add_routes(WA.routes())
    PL.init(_rl, set_webhook, lambda: bot_of(TN.OWNER)); app.add_routes(PL.routes())
    app.router.add_get("/healthz", healthz)
    app.router.add_post("/wh/{tid}/{sec}", webhook)
    app.router.add_post("/dc-webhook", dc_webhook)
    for f in ("style.css", "app.js", "platform.js", "i18n.js", "auth.js", "auth.css", "ru.json", "uz.json", "tg.json", "en.json", "logo.png", "splash.jpg", "Diavex-D-logo.png"):
        app.router.add_get("/" + f, _static(f))
    app.router.add_get("/auth-bg.webp", _img(os.path.join(HERE, "auth-bg.webp")))   # kirish ekrani foni
    for g in C.CATALOG["games"]:
        _regimg(app, g["id"])
    _have = {g["id"] for g in C.CATALOG["games"]}
    for g in C.DX_GAMES:
        if g["id"] not in _have:
            _regimg(app, g["id"])
    app.router.add_get("/ico/{g}", ico); app.router.add_get("/av/{t}", avatar)
    for x in C.PAY:
        _regimg(app, x["id"])
    run = web.AppRunner(app); await run.setup(); await web.TCPSite(run, "0.0.0.0", C.PORT).start()
    await tenants_boot()
    _t = asyncio.create_task(dx_worker()); TASKS.add(_t)
    _b = asyncio.create_task(bk_worker()); TASKS.add(_b)
    _x = asyncio.create_task(xls_worker()); TASKS.add(_x)
    _k = asyncio.create_task(keepalive()); TASKS.add(_k)
    import signal
    def _bye():
        async def one(t):   # har bir do'kon (mijoz) bazasi alohida saqlanadi
            async with TN.use(t):
                BK.get(t.id, {}).update(t=0.0, gt=0.0)   # "hozirgina saqlandi" cheklovini o'chiramiz
                await backup_db(); await gd_backup()
        async def fin():
            try: await asyncio.wait_for(asyncio.gather(*(one(t) for t in TN.active()), return_exceptions=True), 20)
            except Exception: logging.exception("yakuniy zaxira")
            os._exit(0)
        asyncio.get_running_loop().create_task(fin())
    try: asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, _bye)
    except Exception as _e: log.warning("e'tiborsiz xato: %r", _e)
    await dp.start_polling(bot_of(TN.OWNER), handle_signals=False)   # platforma egasining o'z boti polling'da qoladi (avvalgidek)
if __name__ == "__main__":
    asyncio.run(main())
