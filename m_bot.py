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

