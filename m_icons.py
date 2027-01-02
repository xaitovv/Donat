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

