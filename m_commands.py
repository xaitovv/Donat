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

