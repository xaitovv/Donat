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
