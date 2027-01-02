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


