async def set_webhook(t):
    """Mijoz botiga webhook o'rnatadi. True/False."""
    base = public_base()
    if not base.startswith("https://"): logging.error("webhook: PUBLIC_URL yoki MINIAPP_URL (https) kerak"); return False
    try:
        await bot_of(t).set_webhook(f"{base}/wh/{t.id}/{t.secret}", secret_token=t.secret, allowed_updates=["message", "callback_query", "edited_message"], drop_pending_updates=False)
        await set_commands(t, bot_of)
        return True
    except Exception: logging.exception("set_webhook t%s", t.id); return False
async def tenants_boot():
    """Server ishga tushganda barcha faol mijozlarning webhook'ini tiklaydi."""
    for t in TN.active():
        if t.id == 0:
            await set_commands(t, bot_of); continue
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
