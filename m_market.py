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

