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

