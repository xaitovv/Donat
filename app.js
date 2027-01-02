var _window$Telegram;const API = ""; // bir xil server
const T0 = Date.now();
const tg = (_window$Telegram = window.Telegram) === null || _window$Telegram === void 0 ? void 0 : _window$Telegram.WebApp;tg === null || tg === void 0 || tg.ready();tg === null || tg === void 0 || tg.expand();
const $ = (s) => document.querySelector(s);
const S = { u: { balance: 0, spent: 0, ref: "", refs: 0, bonus: 0 }, cat: { games: [], bot: "", support: "" }, tab: "games", view: "menu", game: null, sel: null, pid: "", region: "", hist: { orders: [], fin: [] }, htab: "orders" };S.sup = { items: [] };S.tk = null;
const GRD = ["/api/order", "/api/topup", "/api/receipt", "/api/promo", "/api/mk/new", "/api/mk/buy"],INFL = {};
const rid = () => crypto.randomUUID ? crypto.randomUUID() : Date.now() + "-" + Math.random().toString(36).slice(2);
async function api(p, b) {const g = b && GRD.includes(p);if (g) {if (INFL[p]) return { error: "busy" };INFL[p] = 1;} // ikki marta bosish: oldingi so'rov tugamaguncha yangisi yuborilmaydi
  try {const r = await fetch(API + p, { method: b ? "POST" : "GET", headers: { "Content-Type": "application/json", "X-Init": (tg === null || tg === void 0 ? void 0 : tg.initData) || "", "X-Web": "1", "X-Tenant": window.TN || "0", ...(g ? { "X-Rid": rid() } : {}) }, body: b ? JSON.stringify(b) : undefined });let j = await r.json();if (!b && j && (j.error == "rate" || j.error == "server")) {await new Promise((z) => setTimeout(z, 1200));j = await (await fetch(API + p, { headers: { "X-Init": (tg === null || tg === void 0 ? void 0 : tg.initData) || "", "X-Web": "1", "X-Tenant": window.TN || "0" } })).json();}if (j && j.error == "sub" && !S.locked) lock(j.channels);if (j && j.error == "phone" && !S.locked) lockPhone();if (j && j.error == "blocked" && !S.locked) lockBlocked(j.msg);if (j && j.error == "auth" && !(tg !== null && tg !== void 0 && tg.initData) && !S.locked) {S.locked = true;if (window.showLogin) showLogin();return j;}if (j && j.error == "auth" && !S.locked) {S.locked = true;const m = { uz: "Sessiya eskirdi. Ilovani yoping va botdan qayta oching.", tg: "Сессия гузаштааст. Иловаро пӯшед ва аз нав аз бот кушоед.", ru: "Сессия истекла. Закройте и снова откройте приложение из бота.", en: "Session expired. Close this app and reopen it from the bot." }[LANG] || "Session expired, reopen the app.";tg !== null && tg !== void 0 && tg.showAlert ? tg.showAlert(m) : alert(m);if (tg && tg.close) tg.close();}return j;} catch (e) {return null;} finally {if (g) delete INFL[p];}}
const SUBT = { uz: ["Obuna bo'ling", "Ilovadan foydalanish uchun quyidagi kanallarga obuna bo'ling", "Tekshirish", "Siz hali hamma kanalga obuna bo'lmagansiz!"], tg: ["Обуна шавед", "Барои истифодаи барнома ба каналҳои зерин обуна шавед", "Тафтиш", "Шумо ҳанӯз ба ҳамаи каналҳо обуна нашудаед!"], ru: ["Подпишитесь", "Чтобы пользоваться приложением, подпишитесь на каналы ниже", "Проверить", "Вы ещё не подписались на все каналы!"], en: ["Subscribe", "Please subscribe to the channels below to use the app", "Check", "You haven't subscribed to all channels yet!"] };
function lock(chs) {S.locked = true;const s = SUBT[LANG] || SUBT.ru;$("#splash").classList.add("hide");$("#nav").style.display = "none";if (tg) tg.BackButton.hide();
  $("#app").innerHTML = `<div style="padding:40px 16px;text-align:center"><div class="ico-lg">${I("lock", 36)}</div><h2 style="margin:12px 0 6px">${s[0]}</h2><p style="color:var(--mut);margin:0 0 20px">${s[1]}</p>` + (chs || []).map((c) => `<a class="btn" style="display:block;margin-bottom:10px;text-decoration:none;box-sizing:border-box" href="${esc(c.url)}" onclick="event.preventDefault();openCh('${esc(c.url)}')">${esc(c.name)}</a>`).join("") + `<button class="btn" style="margin-top:10px" onclick="unlock()">${s[2]}</button></div>`;}
const PHT = { uz: ["Telefon raqam kerak", "Botga qaytib, «📱 Nomerni yuborish» tugmasi orqali o'z raqamingizni yuboring. Raqamsiz xarid qilib va balansni to'ldirib bo'lmaydi.", "Tekshirish", "Botga qaytish", "Raqam hali yuborilmagan!"], tg: ["Рақами телефон лозим аст", "Ба бот баргардед ва бо тугмаи «📱 Фиристодани рақам» рақами худро фиристед. Бе рақам харид кардан ва балансро пур кардан мумкин нест.", "Тафтиш", "Бозгашт ба бот", "Рақам ҳанӯз фиристода нашудааст!"], ru: ["Нужен номер телефона", "Вернитесь в бота и отправьте свой номер кнопкой «📱 Отправить номер». Без номера нельзя покупать и пополнять баланс.", "Проверить", "Вернуться в бота", "Номер ещё не отправлен!"], en: ["Phone number required", "Go back to the bot and share your number with the «📱 Share number» button. You can't buy or top up without it.", "Check", "Back to the bot", "Number not shared yet!"] };
function lockPhone() {S.locked = true;S.phoneLock = true;const s = PHT[LANG] || PHT.ru;$("#splash").classList.add("hide");$("#nav").style.display = "none";if (tg) tg.BackButton.hide();
  $("#app").innerHTML = `<div style="padding:40px 16px;text-align:center"><div class="ico-lg">${I("phone", 36)}</div><h2 style="margin:12px 0 6px">${s[0]}</h2><p style="color:var(--mut);margin:0 0 20px">${s[1]}</p><button class="btn" style="display:block;width:100%;margin-bottom:10px" onclick="tg&&tg.close?tg.close():0">${s[3]}</button><button class="btn" style="margin-top:10px" onclick="unlock()">${s[2]}</button></div>`;}
function lockBlocked(m) {S.locked = true;$("#splash").classList.add("hide");$("#nav").style.display = "none";if (tg) tg.BackButton.hide();
  $("#app").innerHTML = `<div style="padding:60px 20px;text-align:center"><div class="ico-lg">${I("ban", 36)}</div><h2 style="margin:14px 0 10px">${esc((m || "").split("\n")[0])}</h2><p style="color:var(--mut)">${esc((m || "").split("\n").slice(1).join(" "))}</p></div>`;}
function openCh(u) {if (tg && u.includes("t.me")) tg.openTelegramLink(u);else window.open(u, "_blank");}
async function unlock() {const s = SUBT[LANG] || SUBT.ru;const r = await api("/api/me");if (r && !r.error) {S.locked = false;$("#nav").style.display = "";init();} else if (r && r.error == "sub") {lock(r.channels);tg !== null && tg !== void 0 && tg.showAlert ? tg.showAlert(s[3]) : alert(s[3]);} else if (r && r.error == "phone") {const p = PHT[LANG] || PHT.ru;lockPhone();tg !== null && tg !== void 0 && tg.showAlert ? tg.showAlert(p[4]) : alert(p[4]);}}
const fmt = (n) => (+n).toLocaleString("ru", { maximumFractionDigits: 2 });
// Sahifa darrov ochiladi, serverdagi yangi ma'lumot fonda olinadi va o'zgargan bo'lsagina qayta chiziladi
const HAVE = {},URLS = { hist: () => "/api/history", sup: () => S.u.admin ? "/api/admin/tickets" : "/api/tickets", rev: () => "/api/reviews", ntf: () => "/api/notes" },KEY = { hist: "hist", sup: "sup", rev: "rv", ntf: "nt" };
async function pull(v) {const r = await api(URLS[v]());if (!r || r.error || v != "hist" && !r.items) return false;const ch = !HAVE[v] || JSON.stringify(S[KEY[v]]) != JSON.stringify(r);S[KEY[v]] = r;HAVE[v] = 1;if (v == "hist") S.histAt = new Date();return ch;}
function redraw(v) {var _document$activeEleme;if (S.view != v || (_document$activeEleme = document.activeElement) !== null && _document$activeEleme !== void 0 && _document$activeEleme.matches("input,textarea")) return;const y = scrollY;render();scrollTo(0, y);}
async function freshMe(v) {S._me = Date.now();const a = JSON.stringify(S.u);await refreshMe();if (JSON.stringify(S.u) != a) redraw(v);}
async function go(v) {S.view = v;render();scrollTo(0, 0);pgIn();
  if (URLS[v]) {const first = !HAVE[v];const ch = await pull(v);if (first) HAVE[v] = 1;if (ch || first || v == "hist") redraw(v);}
  if (v == "ntf") await ntSeen();
  if (v == "sup" || v == "menu" && Date.now() - (S._me || 0) > 20000) await freshMe(v);}
function prefetch() {setTimeout(() => {if (!S.locked) Object.keys(URLS).forEach((v) => {if (!HAVE[v]) pull(v);});}, 300);}
/* Liquid Glass: faol tab ostidagi "linza" pufagi keyingisiga sirpanib o'tadi */
function navLens() {const n = document.getElementById("nav");if (!n || !n.offsetWidth) return;const l = document.createElement("i");l.className = "lens";n.insertBefore(l, n.firstChild);const a = n.querySelector("a.on:not(.chat)");if (!a || a === n.querySelectorAll("a")[2]) {l.style.opacity = "0";return;}const P = navLens.p,x = a.offsetLeft,w = a.offsetWidth;if (P) {l.style.transition = "none";l.style.width = P.w + "px";l.style.transform = "translateX(" + P.x + "px)";void l.offsetWidth;l.style.transition = "";}l.style.width = w + "px";l.style.transform = "translateX(" + x + "px)";navLens.p = { x: x, w: w };}
const NAV = [["menu", "home", "home"], ["games", "pad", "games"], ["friends", "gift", "gifts"], ["hist", "hist", "history"], ["set", "user", "profile"]];
const BK = "dxboot" + (window.TN && window.TN != "0" ? window.TN : ""),bootUid = () => {var _tg$initDataUnsafe;return (tg === null || tg === void 0 || (_tg$initDataUnsafe = tg.initDataUnsafe) === null || _tg$initDataUnsafe === void 0 || (_tg$initDataUnsafe = _tg$initDataUnsafe.user) === null || _tg$initDataUnsafe === void 0 ? void 0 : _tg$initDataUnsafe.id) || 0;};
function bootSave() {try {if (S.u && S.u.ref !== undefined && S.cat && S.cat.games) localStorage.setItem(BK, JSON.stringify({ uid: bootUid(), me: S.u, cat: S.cat }));} catch (e) {}}
function bootLoad() {try {const c = JSON.parse(localStorage.getItem(BK) || "null");return c && c.uid == bootUid() && c.me && c.me.ref !== undefined && c.cat && c.cat.games ? c : null;} catch (e) {return null;}}
const hideSplash = () => setTimeout(() => $("#splash").classList.add("hide"), Math.max(0, 300 - (Date.now() - T0)));
function deepLink() {const q = new URLSearchParams(location.search),gq = q.get("go");if (gq == "hist") go("hist");else if (gq == "support") go("sup").then(() => {const id = +q.get("t");if (id) openTk(id);});}
async function init() {
  if (localStorage.getItem("light")) document.body.classList.add("light");
  const bc = bootLoad(),pL = Promise.resolve(setLang(localStorage.getItem("lang") || "ru")).catch(() => {}),pM = api("/api/me"),pC = api("/api/catalog");
  if (bc) {// oxirgi ma'lumot bilan darrov ochamiz (2 soniyada), yangisini fonda olamiz
    await pL;if (S.locked) return;
    S.u = bc.me;S.cat = bc.cat;render();deepLink();hideSplash();prefetch();
    const me = await pM,cat = await pC;if (S.locked) return;
    const a = JSON.stringify([S.u, S.cat]);
    if (me && !me.error) {S.u = me;S.balAt = new Date();const w = $("#wtime");if (w) w.textContent = balTime();if (me.lang && me.lang !== LANG) await setLang(me.lang);}
    if (cat) S.cat = cat;
    if (JSON.stringify([S.u, S.cat]) != a && S.view == "menu") render();
    bootSave();return;}
  let me = await pM,cat = await pC;await pL;
  for (let i = 0; i < 3 && !S.locked && (!me || me.error && me.error != "sub" && me.error != "phone" && me.error != "blocked"); i++) {await new Promise((z) => setTimeout(z, 600));me = await api("/api/me");}
  if (S.locked) return;
  if (me && !me.error) {S.u = me;S.balAt = new Date();if (me.lang && me.lang !== LANG) await setLang(me.lang);}
  if (cat) S.cat = cat;
  render();deepLink();hideSplash();prefetch();bootSave();}
setInterval(bootSave, 10000);
// Skeleton: yuklanayotganda sahifa shaklidagi kulrang bloklar
function skel(kind, n = 5) {
  const b = (c) => `<i class="sk ${c}"></i>`,rep = (h, k) => Array(k).fill(h).join("");
  const row = `<div class="sk-row">${b("sk-av")}<div>${b("sk-l")}${b("sk-s")}</div>${b("sk-v")}</div>`,card = `<div class="sk-card">${b("sk-l")}${b("sk-s")}${b("sk-l")}</div>`;
  const body = kind == "hist" ? `${b("sk-tabs")}<div class="sk-chips">${rep(b("sk-chip"), 3)}</div><div class="sk-box">${rep(row, n)}</div>` :
    kind == "rev" ? `${b("sk-h")}${b("sk-big")}${rep(card, 3)}` : kind == "cards" ? rep(card, n) : kind == "grid" ? `${b("sk-h")}<div class="sk-grid">${rep(b("sk-tile"), 9)}</div>` : kind == "home" ? `${b("sk-big")}${b("sk-h")}<div class="sk-grid">${rep(b("sk-tile"), 9)}</div>` : `<div class="sk-box">${rep(row, n)}</div>`;
  return `<div class="skw" role="status" aria-busy="true">${body}</div>`;}
function render() {
  if (S.locked) return;
  const v = S.view,m = { games: gamesv, menu, game, topup, meth, hist, friends, set, rev, ntf: ntfv, sup: supv, tk: tkv, top: topv, res: resv, adm, adgs, admg, adu, adus, ads, adt, ada, adb, pay: payv, plat: platv, abots: abv, adp, mkn, mkd, mkm },sub = ["adt", "mkn", "mkd", "mkm", "game", "topup", "meth", "pay", "rev", "ntf", "res", "sup", "tk", "adm", "adgs", "admg", "adu", "adus", "ads", "ada", "adb", "adp", "plat", "abots"].includes(v);
  $("#app").innerHTML = URLS[v] && !HAVE[v] ? skel(v) : m[v]();
  const hc = document.body.classList.contains("light") ? "#e6f0ff" : "#030a1c";try {var _tg$setHeaderColor, _tg$setBackgroundColo;tg === null || tg === void 0 || (_tg$setHeaderColor = tg.setHeaderColor) === null || _tg$setHeaderColor === void 0 || _tg$setHeaderColor.call(tg, hc);tg === null || tg === void 0 || (_tg$setBackgroundColo = tg.setBackgroundColor) === null || _tg$setBackgroundColo === void 0 || _tg$setBackgroundColo.call(tg, hc);} catch (e) {}
  const nn = v == "res" || v == "tk" || sub && !["sup", "tk"].includes(v);document.body.classList.toggle("chatv", v == "tk");$("#nav").style.display = nn ? "none" : "";document.body.classList.toggle("nonav", nn);
  const at = ["sup", "tk"].includes(v) ? "sup" : v == "top" ? "friends" : ["set", "plat"].includes(v) ? "set" : ["adm", "adgs", "admg", "adu", "adus", "ads", "adt", "ada", "adb", "adp", "abots"].includes(v) ? "" : sub ? "menu" : v;
  $("#nav").innerHTML = NAV.map(([k, i, n]) => `<a class="${at == k ? "on" : ""}" onclick="go('${k}')">${k == "sup" ? `<i class="nbw">${I(i)}${sbd(S.u.sup_unread)}</i>` : I(i)}<span>${t(n)}</span></a>`).join("");navLens();
  if (tg) tg.BackButton[sub || v == "top" ? "show" : "hide"]();if (window.webBack) webBack(sub || v == "top");}
window.goBack = () => S.view == "adgs" && S.asrc ? (S.asrc = null, render()) : go({ plat: "set", top: "friends", tk: "sup", admg: "adgs", adgs: "adm", adm: "set", adu: "adm", adus: "adu", ads: "adm", ada: "adm", adb: "adm", adp: "adm", abots: "adm" }[S.view] || "menu");tg === null || tg === void 0 || tg.BackButton.onClick(goBack);
const DMD = (id, w = 100) => `<svg class="dmd" width="${w}" viewBox="0 0 100 92" aria-hidden="true"><defs><linearGradient id="${id}a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d6f0ff"/><stop offset="1" stop-color="#58b2ff"/></linearGradient><linearGradient id="${id}b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7accff"/><stop offset="1" stop-color="#1a5cf0"/></linearGradient><linearGradient id="${id}c" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2f84ff"/><stop offset="1" stop-color="#0a38b8"/></linearGradient></defs><polygon points="28,8 72,8 60,30 40,30" fill="url(#${id}a)"/><polygon points="5,30 28,8 40,30" fill="url(#${id}b)"/><polygon points="95,30 72,8 60,30" fill="url(#${id}c)"/><polygon points="5,30 40,30 50,88" fill="url(#${id}b)"/><polygon points="40,30 60,30 50,88" fill="url(#${id}a)" opacity=".92"/><polygon points="60,30 95,30 50,88" fill="url(#${id}c)"/><path d="M28 8 72 8 95 30 50 88 5 30Z M5 30H95M40 30 50 88 60 30M28 8 40 30M72 8 60 30" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="1.2" stroke-linejoin="round"/></svg>`;
const GIFTART = () => `<svg class="gart" viewBox="0 0 120 112" aria-hidden="true"><defs><linearGradient id="gbf" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3f93ff"/><stop offset="1" stop-color="#0c47d4"/></linearGradient><linearGradient id="gbs" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1b5ee8"/><stop offset="1" stop-color="#0a35a8"/></linearGradient><linearGradient id="gbt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8cc8ff"/><stop offset="1" stop-color="#3a8cff"/></linearGradient><linearGradient id="ggd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe99a"/><stop offset="1" stop-color="#f1a21b"/></linearGradient></defs>
<ellipse cx="58" cy="106" rx="46" ry="6" fill="#000" opacity=".22"/>
<rect x="20" y="62" width="62" height="44" rx="2" fill="url(#gbf)"/><polygon points="82,62 100,52 100,96 82,106" fill="url(#gbs)"/>
<rect x="14" y="46" width="74" height="18" rx="3" fill="url(#gbf)"/><polygon points="14,46 32,36 106,36 88,46" fill="url(#gbt)"/><polygon points="88,46 106,36 106,54 88,64" fill="url(#gbs)"/>
<rect x="45" y="46" width="14" height="60" fill="url(#ggd)"/><polygon points="45,46 63,36 77,36 59,46" fill="url(#ggd)"/><polygon points="59,46 77,36 77,54 59,64" fill="#d98a10"/>
<path d="M56 36C38 38 28 20 42 15c9-3 14 10 14 21Z" fill="url(#ggd)"/><path d="M60 36C78 38 88 20 74 15c-9-3-14 10-14 21Z" fill="url(#ggd)"/><circle cx="58" cy="36" r="6" fill="#f5b52a"/>
<g fill="#fff" opacity=".9"><circle cx="12" cy="24" r="2.2"/><circle cx="108" cy="22" r="2"/><circle cx="104" cy="70" r="1.6"/></g></svg>`;
const bdg = (g) => g.dx ? '<b class="bdg a">AUTO</b>' : g.new ? '<b class="bdg n">NEW</b>' : "";
const iu = (id) => String(id).startsWith("g_") ? `/ico/${id}` : `/${id}.webp?v=8`;
const gi = (g, fail = "this.style.display='none';this.parentNode.classList.add('got')") => `<img class="gimg" decoding="async" loading="lazy" src="${iu(g.id)}" onload="this.parentNode.classList.add('got')" onerror="${fail}">`;
const hi = (p, w = 24) => `<svg width="${w}" height="${w}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
S.hideBal = !!localStorage.getItem("hidebal");
const balTime = () => {const d = S.balAt;if (!d) return "";const p = (n) => String(n).padStart(2, "0");return `${p(d.getDate())}.${p(d.getMonth() + 1)}.${p(d.getFullYear() % 100)} - ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;};
function toggleBal() {S.hideBal = !S.hideBal;S.hideBal ? localStorage.setItem("hidebal", "1") : localStorage.removeItem("hidebal");render();}
async function reloadBal() {if (S.balLoad) return;S.balLoad = true;render();
  const [r] = await Promise.all([api("/api/me"), new Promise((z) => setTimeout(z, 900))]);
  S.balLoad = false;if (r && !r.error) {Object.assign(S.u, r);S.balAt = new Date();} else toast(t("err"));
  if (S.view == "menu") render();}
function buyAcc(n) {const x = S.cat.accounts[n];modal(esc(x.title), t("acc_ask"), t("support"), () => {var _navigator$clipboard;(_navigator$clipboard = navigator.clipboard) === null || _navigator$clipboard === void 0 || _navigator$clipboard.writeText(`${x.title} — ${x.price} TJS (${x.id})`);go("sup");});}
function gamesv() {return `<h1 style="margin:10px 0 16px">${t("all_games")}</h1><div class="grid3">${S.cat.games.map((g) => `<div class="game" onclick="openGame('${g.id}')"><i style="background:${esc(g.color)}">${gi(g)}${esc(g.icon)}${bdg(g)}</i>${esc(g.name)}</div>`).join("")}</div>`;}
function menu() {var _tg$initDataUnsafe2;const u = S.u,tgu = (tg === null || tg === void 0 || (_tg$initDataUnsafe2 = tg.initDataUnsafe) === null || _tg$initDataUnsafe2 === void 0 ? void 0 : _tg$initDataUnsafe2.user) || { first_name: S.u.name || "" };
  const games = S.cat.games.filter((g) => g.ico !== false).map((g) => `<div class="game" onclick="openGame('${g.id}')"><i style="background:${esc(g.color)}">${gi(g, "this.closest('.game').remove()")}${esc(g.icon)}${bdg(g)}</i>${esc(g.name)}</div>`).join("");
  const accs = (S.u.tenant ? [] : S.cat.accounts || []).map((x, n) => `<div class="card acc">${x.img ? `<img src="${esc(x.img)}" onerror="this.remove()">` : ""}<b>${esc(x.title)}</b><small>${esc(x.game || "")}</small>${x.desc ? `<p>${esc(x.desc)}</p>` : ""}<button class="btn" onclick="buyAcc(${n})">${t("acc_buy")} · ${fmt(x.price)} TJS</button></div>`).join("");
  const body = S.tab == "acc" ? mkTop() + mkCards() + (accs || (!S.mk && !S.u.tenant ? skel("cards", 2) : S.mk && S.mk.length ? "" : `<div class="card" style="text-align:center;color:var(--mut)">${t("acc_empty")}</div>`)) : `<div class="grid3">${games}</div>`;
  const rt = u.rating && u.rating.count ? u.rating : null;
  return `<div class="hm"><div class="tbar dx"><button class="hbtn dxb hmb" onclick="drOpen()" aria-label="menu">${hi('<path d="M4 7h16M4 12h16M4 17h16"/>')}</button>
  <div class="dxbrand" onclick="drOpen()"><i class="ar ar-logo"></i><div><b>DIAVEX <span>SHOP</span></b><small>${t("dx_tag")}</small></div></div>
  <button class="hbtn dxb" onclick="go('ntf')" aria-label="${t("notif")}">${I("bell", 24)}${u.notif_unread > 0 ? `<i class="dxn">${u.notif_unread > 9 ? "9+" : u.notif_unread}</i>` : ""}</button>
  <button class="hbtn dxb" onclick="go('set')" aria-label="${t("profile")}">${I("user", 24)}</button></div>
  <div class="bcard${S.balLoad ? " loading" : ""}"><div class="bl"><div class="bh"><i class="ar ar-wallet"></i><span>${t("balance")}:</span></div>
   <div class="wtop"><b class="wsum">${S.hideBal ? "••••" : fmt(u.balance)} <span>TJS</span></b>
   <button class="wi" onclick="toggleBal()" aria-label="${t("balance")}">${hi('<path d="M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12z"/><circle cx="12" cy="12" r="3"/>' + (S.hideBal ? '<path d="M4 4l16 16"/>' : ""))}</button></div>
   <div class="bt"><i class="ar ar-clock"></i><small id="wtime">${balTime()}</small>
   <button class="wi" id="wref" onclick="reloadBal()" aria-label="refresh">${hi('<path d="M20 11a8 8 0 0 0-14-4.500L4 9M4 4v5h5M4 13a8 8 0 0 0 14 4.500l2-2.500M20 20v-5h-5"/>', 17)}</button></div></div>
   <div class="bgem"><i class="ar ar-gem"></i></div>
   <div class="bact"><button class="bplus" onclick="go('topup')"><i>${hi('<path d="M12 5v14M5 12h14"/>', 22)}</i><span>${t("btn_topup")}</span></button><button class="bbon" onclick="openPromo()"><i class="ar ar-bgift"></i><span>${t("promo_title")}</span></button></div></div>
  ${nyBanner() || rwBanner()}
  <div class="rtc" onclick="openReviews()"><i class="ar ar-medal"></i><div class="rtn"><b>${rt ? rt.avg.toFixed(1) : "—"}</b> ${rstars(rt ? rt.avg : 0)} <small>· ${rt && rt.count || 0} ${t("ratings_n")}</small></div><span class="rtch">${I("chev", 22)}</span></div>
  <div class="seg"><a class="${S.tab != "acc" ? "on" : ""}" onclick="S.tab='games';render()">${t("games")}</a><a class="${S.tab == "acc" ? "on" : ""}" onclick="S.tab='acc';render();mkLoad()">${t("accounts")}</a></div>
  ${S.tab == "acc" ? "" : `<div class="sech"><b>🔥 ${t("popular")}</b><a onclick="go('games')">${t("see_all")} →</a></div>`}${body}</div>`;}
const gfields = (g) => g.fields && g.fields.length ? g.fields : [{ key: "player_id", label: "" }];
const flabel = (f) => f.key == "player_id" ? t("enterid") : f.key == "telegram_username" ? "Telegram @username" : f.label || f.key;
const gregs = (g) => g.regions || [];
const qtyOk = (g) => !!g.stars && S.qty >= g.stars.min && S.qty <= g.stars.max;
const starsTotal = (g) => Math.ceil(g.stars.unit * S.qty * 10 - 1e-9) / 10;
function openGame(id) {const g = S.cat.games.find((x) => x.id == id);if (!g) return;S.reward = false;S.game = g;S.sel = null;S.fv = {};S.checked = false;S.nick = "";S.idmsg = "";S.nowarn = false;S.checking = false;
  S.qty = g.stars ? g.stars.presets[0] || g.stars.min : 1;S.region = g.clan ? "" : gregs(g)[0] || "";S.ack1 = S.ack2 = false;S.ptab = Object.keys(g.tabs)[0] || "";if (g.clan) S.sel = ((Object.values(g.tabs)[0] || [])[0] || {}).id || null;S.saved = [];go("game");loadSaved();}
const availTabs = (g) => Object.keys(g.tabs).filter((k) => g.tabs[k].some((i) => !i.region || !S.region || i.region == S.region));
function pickR(i) {S.region = gregs(S.game)[i];if (!S.game.clan) S.sel = null;render();}
function pickT(i) {S.ptab = availTabs(S.game)[i];S.sel = null;render();}
function setQty(v, live) {S.qty = Math.max(0, Math.floor(+v || 0));if (!live) return render();const g = S.game,b = $("#bbtn"),tt = $("#tot");if (tt) tt.textContent = fmt(starsTotal(g)) + " " + t("cur");if (b) b.disabled = !(S.checked && qtyOk(g));}
function pico(n, tb) {const x = (String(n) + " " + String(tb || "")).toLowerCase(),W = (c) => `<svg viewBox="0 0 48 48" class="pi2" aria-hidden="true">${c}</svg>`;
  if (/pass|пропуск|прокач|elite|prime|royale|level|лвл|lvl/.test(x)) return W('<rect x="9" y="5" width="30" height="38" rx="6" fill="#f59e0b"/><rect x="9" y="5" width="30" height="12" rx="6" fill="#fbbf24"/><rect x="15" y="24" width="18" height="3" rx="1.5" fill="#fff" opacity=".85"/><rect x="15" y="31" width="12" height="3" rx="1.5" fill="#fff" opacity=".6"/><circle cx="24" cy="11" r="3" fill="#fff" opacity=".9"/>');
  if (/ваучер|voucher|weekly|monthly|недел|месяч|ҳафта|моҳ|haft|oylik/.test(x)) return W('<rect x="4" y="12" width="40" height="24" rx="6" fill="#a855f7"/><rect x="4" y="12" width="40" height="9" rx="5" fill="#c084fc"/><circle cx="4" cy="24" r="4" fill="var(--card2)"/><circle cx="44" cy="24" r="4" fill="var(--card2)"/><path d="M24 20l2.2 4.6 5 .6-3.7 3.4 1 5L24 31l-4.5 2.6 1-5-3.7-3.4 5-.6z" fill="#fff" opacity=".9"/>');
  if (/premium|премиум|crown/.test(x)) return W('<path d="M6 36l-2-20 10 8 10-14 10 14 10-8-2 20z" fill="#fbbf24"/><rect x="6" y="36" width="36" height="5" rx="2" fill="#f59e0b"/><circle cx="24" cy="10" r="3" fill="#fde68a"/>');
  if (/⭐|star|звезд/.test(x)) return W('<path d="M24 4l6.2 12.8 14 1.9-10.2 9.8 2.6 13.9L24 35.7 11.4 42.4l2.6-13.9L3.8 18.7l14-1.9z" fill="#facc15"/>');
  if (/\buc\b|coin|монет|gold|silver|point|cp\b|wow|gem|\bfc\b|robux|robl|bigo|beans|steam|\$/.test(x) && !/алмаз|diamond|almos/.test(x)) return W('<circle cx="24" cy="24" r="19" fill="#fbbf24"/><circle cx="24" cy="24" r="14" fill="none" stroke="#f59e0b" stroke-width="3"/><path d="M24 14v20M19 19h8a3 3 0 010 6h-6a3 3 0 000 6h8" fill="none" stroke="#b45309" stroke-width="2.6" stroke-linecap="round"/>');
  return W('<polygon points="24,5 41,18 24,43 7,18" fill="#0ea5e9"/><polygon points="24,5 32,18 24,43 16,18" fill="#38bdf8"/><polygon points="7,18 41,18 24,5" fill="#7dd3fc"/><polygon points="24,5 18,18 24,18" fill="#e0f2fe" opacity=".7"/>');}
function game() {const g = S.game;if (!g) return "";if (g.clan) return clanv(g);
  const fs = gfields(g),regs = gregs(g),tabs = availTabs(g);if (!tabs.includes(S.ptab)) S.ptab = tabs[0] || S.ptab;const items = (g.tabs[S.ptab] || []).filter((i) => !i.region || !S.region || i.region == S.region),vals = fs.map((f) => S.fv[f.key] || "").join(" / ");
  const idcard = S.checked ? `<div style="display:flex;align-items:center;gap:14px;background:#10302a;border:1px solid #1a5c4a;border-radius:20px;padding:14px 16px"><div style="width:48px;height:48px;border-radius:50%;background:#16463b;color:#22c993;display:grid;place-items:center;flex:none">${I("check", 24)}</div><div style="flex:1;min-width:0">${S.nick ? `<b class="nk" style="font-size:18px">${esc(S.nick)}</b><div class="ok" style="font-size:15px">${esc(vals)}</div>` : S.nowarn ? `<b class="tr" style="font-size:18px">${esc(vals)}</b>` : `<b class="tr" style="font-size:18px">ID: ${esc(vals)}</b><div style="color:#f5a623;font-size:14px;margin-top:4px">${ic("alert", 14)}${t("id_unv")}</div>`}<a onclick="S.checked=false;S.nick='';render()" style="display:block;width:fit-content;margin-left:auto;padding:6px 0 0 12px;color:var(--mut)">${t("change")}</a></div></div>` :
  `${fs.map((f, fi) => {const k = String(f.key).replace(/[^\w.\-]/g, ""),v = S.fv[f.key] || "";return `<div class="fw${fi == 0 ? " h" : ""}"><label class="flb" for="fi_${k}">${esc(flabel(f))}</label><div class="fwi"><input id="fi_${k}" placeholder="" value="${esc(v)}" oninput="S.fv['${k}']=this.value;fxi(this)"><div class="fa"><a class="fx" onclick="clrF('${k}')" style="display:${v ? "flex" : "none"}">✕</a>${fi == 0 ? `<a class="fh" onclick="openHist()">${I("hist", 22)}</a>` : ""}</div></div></div>`;}).join("")}${S.idmsg ? `<div id="idm" style="margin:-6px 2px 14px">${t(S.idmsg == "noid" ? "id_bad" : "id_fmt")}</div>` : ""}<button class="btn" ${S.checking ? "disabled" : ""} onclick="chk()">${S.checking ? t("checking") : g.nocheck ? t("continue") : t("check")}</button>`;
  const rc = regs.length ? `<div class="card"><div class="lbl">${t("region")}</div><div class="reg">${regs.map((r, i) => `<a class="${S.region == r ? "on" : ""}" onclick="pickR(${i})">${esc(g.region_titles && g.region_titles[r] || r)}</a>`).join("")}</div></div>` : "";
  const sc = g.stars ? `<div class="card"><div class="lbl">${t("qty")}</div><div class="reg chips" style="margin:0 0 12px">${g.stars.presets.map((p) => `<a class="${S.qty == p ? "on" : ""}" onclick="setQty(${p})">${p} ${ic("star", 13)}</a>`).join("")}</div><input type="number" inputmode="numeric" min="${g.stars.min}" max="${g.stars.max}" value="${S.qty}" oninput="setQty(this.value,1)"><div style="display:flex;justify-content:space-between;margin-top:14px;font-size:18px"><b>${t("total")}</b><b id="tot">${fmt(starsTotal(g))} ${t("cur")}</b></div><small style="color:var(--mut)">${g.stars.min} – ${g.stars.max}</small></div>` : "";
  const tb = !g.stars && tabs.length > 1 ? `<div class="seg">${tabs.map((k, i) => `<a class="${S.ptab == k ? "on" : ""}" onclick="pickT(${i})">${esc(k)}</a>`).join("")}</div>` : "";
  const grid = g.stars ? "" : `<div class="lbl">${t("pick")}</div>${tb}<div class="grid3" style="grid-template-columns:1fr 1fr">${items.map((i) => `<div class="pk ${S.sel == i.id ? "on" : ""}" onclick="S.sel='${esc(i.id)}';render()">${i.off ? `<em>-${i.off}%</em>` : ""}${pico(i.name, S.ptab)}<div class="pt"><b>${esc(i.name)}</b><span>${fmt(i.price)} ${t("cur")}</span></div></div>`).join("")}</div>`;
  const rwm = !!(S.reward && S.u.reward && S.u.reward.game == g.id && !g.stars),rwcard = rwm ? `<div class="card" style="border-color:var(--pr);text-align:center;padding:22px 16px"><div class="ico-lg">${I("gift", 36)}</div><b style="font-size:21px;display:block;margin-top:6px">${esc(S.u.reward.name)}</b><div style="color:#22c993;font-weight:800;font-size:18px;margin-top:8px">${t("rw_free")}</div></div>` : "";const can = S.checked && (rwm ? true : g.stars ? qtyOk(g) : !!S.sel);
  return `<div class="card top" style="margin:0 0 14px"><div class="av" style="background:${g.color};border-radius:14px;position:relative">${gi(g)}${g.icon}</div><div><b>${esc(g.name)}</b><br><small style="color:var(--mut)">${esc(g.sub)}</small></div></div>
  ${(g.info || []).map((b) => `<div class="card">${b.img ? `<img src="${esc(b.img)}" style="width:100%;border-radius:14px;display:block">` : ""}${b.txt ? `<div style="${b.img ? "margin-top:12px;" : ""}white-space:pre-wrap;line-height:1.5;font-size:15px">${esc(b.txt)}</div>` : ""}</div>`).join("")}
  ${!g.stars && !Object.keys(g.tabs).length ? `<div class="card" style="color:var(--mut);text-align:center">${t("soon")}</div>` : `<div class="card">${S.checked ? `<div class="lbl">${g.nocheck ? "TELEGRAM" : t("playerid")}</div>` : ""}${idcard}</div>${rc}${rwm ? rwcard : sc + grid}
  <div class="buy"><button class="btn" id="bbtn" ${can ? "" : "disabled"} onclick="buy()">${rwm ? t("rw_get") : t("choose")}</button></div>`}`;}

const CL = {
  uz: { intro: "Botlar sizning klaningiz nomidan o'yinga kirib, shon ballarini yig'adi. Ballar, daraja va a'zolar buyurtma sahifasida jonli ko'rinadi.", s1: "Avval o'yinda klanni sozlang", s1s: "O'yinda: Klan → Klan sozlamalari → <b>Tasdiqlash usuli</b>. Aynan rasmdagidek qiling:",
    b: ["<b>Avto tasdiqlash — «Yoqilgan».</b> Shunda botlar klanga sizning ruxsatingizsiz o'zlari kiradi.", "<b>Daraja, KB-reyting, BO-reyting — «Standart».</b> Daraja yoki reytingga cheklov qo'ysangiz, botlar kira olmaydi.", "Klanda <b>bo'sh o'rinlar</b> bo'lishi kerak.", "Xizmat ishlayotgan vaqtda bu sozlamalarni o'zgartirmang."],
    a1: "Men klanni aynan shunday sozladim. Sozlamalar noto'g'ri bo'lib, ballar tushmasa, <b>javobgarlik o'zimda</b> — bunday ishga tushirish uchun pul qaytarilmaydi.", s2: "Klan va region", id: "Klan ID", ph: "Masalan, 3012345678", note: "Norasmiy xizmat. Faqat klan ID sini kiriting, o'yin akkauntining parolini hech qachon kiritmang.", hint: "O'yinda: Klan → klan haqida ma'lumot → ID.", reg: "Klan serveri regioni",
    w: "Ishga tushirishdan oldin o'qing:", wl: ["Klaningiz joylashgan <b>regionni tanlang</b>. Region noto'g'ri bo'lsa, ballar tushmaydi.", "Ishga tushirilgandan keyin pul <b>qaytarilmaydi</b>. Agar ishga tushmasa, buyurtma rad etiladi va pul balansingizga qaytariladi.", "Ballni botlar bilan oshirishni o'yin qoidabuzarlik deb hisoblashi mumkin. Qaror va xavf — klan egasida."], a2: "Men o'qidim va roziman", go: "Ishga tushirish" },
  tg: { intro: "Ботҳо аз номи кланатон ба бозӣ даромада, холҳои шуҳрат ҷамъ мекунанд. Холҳо, сатҳ ва аъзоёни клан дар саҳифаи фармоиш зинда намоён мешаванд.", s1: "Аввал клан-ро дар бозӣ танзим кунед", s1s: "Дар бозӣ: Клан → Танзимоти клан → <b>Усули тасдиқ</b>. Айнан мисли расм кунед:",
    b: ["<b>Тасдиқи худкор — «Фаъол».</b> Он гоҳ ботҳо бе иҷозати шумо худашон ба клан медароянд.", "<b>Сатҳ, КБ-рейтинг, БО-рейтинг — «Пешфарз».</b> Агар маҳдудият гузоред, ботҳо дароида наметавонанд.", "Дар клан бояд <b>ҷойҳои холӣ</b> бошанд.", "То кори хизмат ин танзимотро тағйир надиҳед."],
    a1: "Ман клан-ро айнан ҳамин тавр танзим кардам. Агар танзимот нодуруст бошад ва холҳо наояд, <b>масъулият бар дӯши худам</b> — барои чунин оғоз пул баргардонида намешавад.", s2: "Клан ва минтақа", id: "ID-и клан", ph: "Масалан, 3012345678", note: "Хизмати ғайрирасмӣ. Танҳо ID-и клан-ро ворид кунед, рамзи ҳисоби бозиро ҳеҷ гоҳ ворид накунед.", hint: "Дар бозӣ: Клан → маълумот дар бораи клан → ID.", reg: "Минтақаи сервери клан",
    w: "Пеш аз оғоз хонед:", wl: ["<b>Минтақаеро интихоб кунед</b>, ки клани шумо дар он аст. Минтақаи нодуруст — холҳо намеояд.", "Пас аз оғоз пул <b>баргардонида намешавад</b>. Агар оғоз нашавад, фармоиш рад шуда, пул ба баланс бармегардад.", "Бозӣ метавонад баландбардории холро бо ботҳо вайронкунии қоидаҳо ҳисоб кунад. Қарор ва хатар — бар дӯши соҳиби клан."], a2: "Ман хондам ва розӣ ҳастам", go: "Оғоз кардан" },
  ru: { intro: "Боты заходят в игру за ваш клан и набирают очки славы. Очки, уровень и участников клана видно вживую на странице заказа.", s1: "Сначала настройте клан в игре", s1s: "В игре: Клан → Настройки клана → <b>Метод подтверждения</b>. Сделайте точно как на картинке:",
    b: ["<b>Авто подтверждение — «Вкл.»</b> Тогда боты вступают в клан сами, без вашего одобрения.", "<b>Ур., КБ-рейтинг, БО-рейтинг — «По умолчанию».</b> Если поставить ограничение по уровню или рейтингу, боты не смогут вступить.", "В клане должны быть <b>свободные места</b>.", "Не меняйте эти настройки, пока сервис работает."],
    a1: "Я настроил клан точно так. Если настройки неверные и очки не пошли, <b>отвечаю я сам</b> — деньги за такой запуск не возвращаются.", s2: "Клан и регион", id: "ID клана", ph: "Например, 3012345678", note: "Неофициальный сервис. Вводите только ID клана, никогда не вводите пароль от игрового аккаунта.", hint: "В игре: Клан → информация о клане → ID.", reg: "Регион сервера клана",
    w: "Перед запуском прочитайте:", wl: ["Выберите <b>тот регион, где ваш клан</b>. Не тот регион — очки не пойдут.", "После запуска деньги <b>не возвращаются</b>. Не запустилось — заказ отклонят и деньги вернутся на ваш баланс.", "Накрутку очков ботами игра может посчитать нарушением правил. Решение и риск — на владельце клана."], a2: "Я прочитал и согласен", go: "Запустить" },
  en: { intro: "Bots join the game for your clan and earn glory points. Points, level and clan members are visible live on the order page.", s1: "First, set up your clan in the game", s1s: "In game: Clan → Clan settings → <b>Approval method</b>. Do exactly as in the picture:",
    b: ["<b>Auto approval — “On”.</b> Then bots join the clan by themselves, without your approval.", "<b>Level, KB rating, BO rating — “Default”.</b> If you set a level or rating limit, bots can't join.", "The clan must have <b>free slots</b>.", "Don't change these settings while the service is running."],
    a1: "I set up the clan exactly like this. If the settings are wrong and no points are earned, <b>I am responsible</b> — money for such a launch is not refunded.", s2: "Clan and region", id: "Clan ID", ph: "E.g. 3012345678", note: "Unofficial service. Enter only the clan ID, never enter your game account password.", hint: "In game: Clan → clan info → ID.", reg: "Clan server region",
    w: "Read before launching:", wl: ["Choose <b>the region where your clan is</b>. Wrong region — no points.", "After launch the money is <b>not refunded</b>. If it fails to start, the order is declined and the money returns to your balance.", "The game may treat bot point farming as a rule violation. The decision and risk are the clan owner's."], a2: "I have read and agree", go: "Launch" } };
function clanv(g) {const L = CL[LANG] || CL.ru,it = (Object.values(g.tabs)[0] || [])[0] || { price: 0 },cid = (S.fv.player_id || "").trim(),ok = S.ack1 && S.ack2 && S.region && /^\d{5,14}$/.test(cid);
  const chk = (on, fn, txt) => `<div onclick="${fn}" style="display:flex;gap:12px;align-items:flex-start;border:1px solid var(--line);border-radius:16px;padding:14px;margin-top:12px"><span style="flex:none;width:22px;height:22px;border-radius:6px;border:2px solid ${on ? "#8b7bff" : "var(--mut)"};background:${on ? "#8b7bff" : "none"};color:#fff;display:grid;place-items:center;font-size:15px;line-height:1">${on ? "✓" : ""}</span><span style="line-height:1.45">${txt}</span></div>`;
  const info = (g.info || []).map((b) => `${b.img ? `<img src="${esc(b.img)}" style="width:100%;border-radius:14px;display:block;margin:12px 0">` : ""}${b.txt ? `<div style="white-space:pre-wrap;line-height:1.5;font-size:15px;margin:8px 0">${esc(b.txt)}</div>` : ""}`).join("");
  const regs = gregs(g).map((r, i) => `<div onclick="pickR(${i})" style="display:flex;align-items:center;gap:12px;border:1px solid ${S.region == r ? "#8b7bff" : "var(--line)"};background:${S.region == r ? "#8b7bff1f" : "none"};border-radius:16px;padding:14px;margin-bottom:8px"><span style="flex:none;width:20px;height:20px;border-radius:50%;border:2px solid ${S.region == r ? "#8b7bff" : "var(--mut)"};box-shadow:${S.region == r ? "inset 0 0 0 4px var(--card)" : "none"};background:${S.region == r ? "#8b7bff" : "none"}"></span><b style="flex:1">${esc(g.region_titles && g.region_titles[r] || r)}</b><b>${fmt(it.price)} ${t("cur")}</b></div>`).join("");
  return `<div class="card top" style="margin:0 0 14px"><div class="av" style="background:${g.color};border-radius:14px;position:relative">${gi(g)}${g.icon}</div><div><b>${esc(g.name)}</b><br><small style="color:var(--mut)">${esc(g.sub)}</small></div></div>
  <p style="color:var(--mut);line-height:1.5;margin:0 4px 14px">${L.intro}</p>
  <div class="card"><div class="flex" style="align-items:center;gap:10px"><span style="width:32px;height:32px;border-radius:50%;background:#8b7bff;display:grid;place-items:center;font-weight:800;flex:none">1</span><b style="font-size:18px">${L.s1}</b></div><p style="color:var(--mut);margin:12px 0 0;line-height:1.5">${L.s1s}</p>${info}<ul style="padding-left:20px;line-height:1.5;margin:10px 0">${L.b.map((x) => `<li style="margin-bottom:8px">${x}</li>`).join("")}</ul>${chk(S.ack1, "S.ack1=!S.ack1;render()", L.a1)}</div>
  <div class="card"><div class="flex" style="align-items:center;gap:10px"><span style="width:32px;height:32px;border-radius:50%;background:#8b7bff;display:grid;place-items:center;font-weight:800;flex:none">2</span><b style="font-size:18px">${L.s2}</b></div>
   <div class="lbl" style="margin-top:14px">${L.id}</div><input inputmode="numeric" placeholder="${L.ph}" value="${esc(S.fv.player_id || "")}" oninput="S.fv.player_id=this.value;clanUpd()">
   <div style="background:#3a2f12;color:#facc15;border-radius:14px;padding:12px 14px;margin:12px 0;line-height:1.45">${ic("shield")}${L.note}</div><small style="color:var(--mut)">${L.hint}</small>
   <div class="lbl" style="margin-top:16px">${L.reg}</div>${regs}
   <div style="background:#2a1414;border:1px solid #6b2a2a;border-radius:16px;padding:14px;margin-top:12px;color:#ff8a8a"><b>${ic("alert")}${L.w}</b><ul style="padding-left:20px;line-height:1.5;margin:8px 0 0">${L.wl.map((x) => `<li style="margin-bottom:6px">${x}</li>`).join("")}</ul></div>
   ${chk(S.ack2, "S.ack2=!S.ack2;render()", L.a2)}</div>
  <div class="buy"><button class="btn" id="bbtn" ${ok ? "" : "disabled"} onclick="buy()">${L.go}${S.region ? " · " + fmt(it.price) + " " + t("cur") : ""}</button></div>`;}
function clanUpd() {const b = $("#bbtn");if (b) b.disabled = !(S.ack1 && S.ack2 && S.region && /^\d{5,14}$/.test((S.fv.player_id || "").trim()));}
async function refreshMe() {const r = await api("/api/me");if (r && !r.error) Object.assign(S.u, r);}
const NYT = { uz: ["YANGI YIL CHEGIRMASI", "31-dekabrgacha", "Tugashiga qoldi", "kun", "soat", "daq", "son"], ru: ["НОВОГОДНЯЯ СКИДКА", "до 31 декабря", "До конца акции", "дн", "час", "мин", "сек"], en: ["NEW YEAR SALE", "until December 31", "Ends in", "d", "h", "m", "s"], tg: ["ТАХФИФИ СОЛИ НАВ", "то 31 декабр", "То анҷом", "рӯз", "соат", "дақ", "сон"] };
function nyLeft() {const e = S.cat && S.cat.promo && S.cat.promo.end,ms = e ? e - Date.now() : 0;if (ms <= 0) return null;const x = Math.floor(ms / 1000),p = (n) => String(n).padStart(2, "0"),T = NYT[LANG] || NYT.uz,E = ["coin", "cal", "bolt", "moon"];
  return [[Math.floor(x / 86400), T[3]], [p(Math.floor(x % 86400 / 3600)), T[4]], [p(Math.floor(x % 3600 / 60)), T[5]], [p(x % 60), T[6]]].map(([v, l], i) => `<div class="nyb"><em class="ar ar-${E[i]}"></em><b>${v}</b><small>${l}</small></div>`).join("");}
function nyBanner() {const pr = S.cat && S.cat.promo,c = nyLeft();if (!pr || !c) return "";const T = NYT[LANG] || NYT.uz;
  return `<div class="nyx"><div class="nyxl"><div class="nyxh">${T[0]}</div><div class="nyxp">-${pr.pct}%</div><div class="nyxd"><i class="ar ar-bcal"></i><span>${T[1]}</span></div></div><div class="nyxa"><i class="ar ar-banner"></i></div></div><div class="nyt" id="nyc">${c}</div>`;}
setInterval(() => {const el = document.getElementById("nyc");if (!el) return;const c = nyLeft();if (c == null) return render();el.innerHTML = c;}, 1000);
function rwBanner() {const w = S.u.reward;if (!w) return "";const ready = w.avail > 0,sub = ready ? t("rw_ready") : t("rw_desc").replace("{n}", w.need).replace("{p}", esc(w.name));
  return `<div class="rwb${ready ? " ready" : ""}" onclick="go('friends')"><div class="rwbi">${I("gift", 26)}</div><div style="flex:1;min-width:0"><b>${t("rw_title")}</b><small>${sub}</small></div><span class="rwbc">${Math.min(w.prog, w.need)}/${w.need}</span><span class="rwba">›</span></div>`;}
function rewardCard() {const w = S.u.reward;if (!w) return "";const need = w.need,prog = Math.min(w.prog, need),ready = w.avail > 0,pct = Math.round(prog / need * 100),st = ready ? t("rw_ready") : w.done ? t("rw_done") : t("rw_left").replace("{n}", need - prog),
    segs = need <= 12 ? `<div class="rwseg">${Array.from({ length: need }, (_, i) => `<i class="${i < prog ? "on" : ""}"></i>`).join("")}</div>` : `<div class="rwbar"><i style="width:${pct}%"></i></div>`;
  return `<div class="rw${ready ? " ready" : ""}"><div class="rwgift">${I("gift", 30)}</div><div class="rwtit">${t("rw_title")}</div><div class="rwprize">${esc(w.name)}</div><div class="rwfree">${t("rw_free")}</div><div class="rwdesc">${t("rw_desc").replace("{n}", need).replace("{p}", esc(w.name))}</div>${w.need_paid ? `<div class="rwnote">${t("rw_note")}</div>` : ""}
  <div class="rwnum"><b>${prog}</b><span>/ ${need}</span></div>${segs}<div class="rwst">${st}</div>
  <div class="rwtot"><div><b>${w.have}</b><small>${t("rw_total")}</small></div><div><b>${w.claimed}</b><small>${t("rw_taken")}</small></div></div>
  ${ready ? `<button class="rwbtn" onclick="claimReward()">${t("rw_claim")}${w.avail > 1 ? " ×" + w.avail : ""}</button>` : ""}</div>`;}
function claimReward() {const w = S.u.reward;if (!w || w.avail < 1) return;const g = S.cat.games.find((x) => x.id == w.game);if (!g) return;openGame(g.id);S.reward = true;S.sel = w.item;const tb = Object.keys(g.tabs).find((k) => g.tabs[k].some((i) => i.id == w.item));if (tb) S.ptab = tb;render();}
async function loadSaved(q) {const g = S.game;if (!g) return;const r = await api("/api/saved?game=" + encodeURIComponent(g.id));if (r && r.items && S.game && S.game.id == g.id) {S.saved = r.items;if (!q && S.view == "game" && !S.checked && !S.checking) render();}}
const fdt = (ts) => {const d = new Date(ts * 1000),p = (n) => String(n).padStart(2, "0");return `${p(d.getDate())}.${p(d.getMonth() + 1)} ${p(d.getHours())}:${p(d.getMinutes())}`;};
const idRow = (x, use, del, showGame) => `<div class="hrow"><a onclick="${use}" style="flex:1;min-width:0"><b class="nk">${x.nick ? esc(x.nick) : esc(x.pid)}</b>${x.nick ? `<small class="tr hs">${esc(x.pid)}</small>` : ""}${showGame && x.game_name ? `<small class="tr hs">🎮 ${esc(x.game_name)}</small>` : ""}${x.buys && x.buys.length ? `<div class="hb">🛒 ${t("hist_bought")}: ${x.buys.map((b) => esc(b.n) + (b.c > 1 ? " ×" + b.c : "")).join(", ")}</div>` : ""}<small class="hs">${fdt(x.ts)}</small></a>${del ? `<a onclick="${del}" class="hx">✕</a>` : ""}</div>`;
function fxi(el) {const x = el.parentNode.querySelector(".fx");if (x) x.style.display = el.value ? "flex" : "none";}
function clrF(k) {S.fv[k] = "";S.idmsg = "";const m = document.getElementById("idm");if (m) m.remove();const el = document.getElementById("fi_" + k);if (el) {el.value = "";fxi(el);el.focus();}}
function closeHist() {const o = document.getElementById("hsh");if (o) o.remove();}
function hshDraw() {const o = document.getElementById("hsh");if (!o) return;const a = S.saved || [];o.innerHTML = `<div class="hpn"><div class="hhd"><b>${t("hist_title")}</b><a onclick="closeHist()">✕</a></div>${a.length ? a.map((x, i) => idRow(x, `useSaved(${i})`, `delSaved(${i})`)).join("") : `<p class="hem">${t("hist_empty")}</p>`}</div>`;}
function openHist() {closeHist();const o = document.createElement("div");o.id = "hsh";o.className = "hsh";o.onclick = (e) => {if (e.target === o) closeHist();};document.body.appendChild(o);hshDraw();loadSaved(1).then(hshDraw);}
function applyId(x) {const g = S.game;if (!x || !g) return;closeHist();S.fv = { ...x.fields };if (x.region && gregs(g).includes(x.region) && S.region != x.region) {S.region = x.region;if (!g.clan) S.sel = null;}chk();}
function useSaved(i) {applyId((S.saved || [])[i]);}
function useHid(i) {const x = ((S.hist || {}).ids || [])[i];if (!x) return;openGame(x.game);applyId(x);}
function delSaved(i) {const x = (S.saved || [])[i];if (!x || !S.game) return;S.saved.splice(i, 1);hshDraw();api("/api/saved/del", { game: S.game.id, pid: x.pid });}
async function chk() {const g = S.game,fs = gfields(g);S.idmsg = "";
  for (const f of fs) {const v = (S.fv[f.key] || "").trim();S.fv[f.key] = v;const ok = f.key == "telegram_username" ? /^@?[A-Za-z0-9_]{5,32}$/.test(v) : /^[#@\w.\-]{1,40}$/.test(v);if (!ok) {S.idmsg = "fmt";return render();}}
  S.pid = S.fv[fs[0].key];
  if (g.nocheck) {S.nick = "";S.nowarn = true;S.checked = true;return render();}
  S.nowarn = false;S.checking = true;render();
  const r = await api(`/api/checkid?game=${g.id}&region=${encodeURIComponent(S.region)}&fields=${encodeURIComponent(JSON.stringify(S.fv))}`);S.checking = false;
  if (r && r.error == "noid") {S.idmsg = "noid";return render();}
  if (r && r.error == "bad") {S.idmsg = "fmt";return render();}
  S.nick = r && r.nick || "";S.checked = true;render();}
const CLK = '<svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="#14c38e" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>';
function showRes(o) {S.res = o;go("res");}
function resv() {const o = S.res || {};
  return `<div class="flex" style="align-items:center;gap:14px;margin:6px 0 4px"><div class="av" style="background:var(--card);border:1px solid var(--line);color:var(--tx);width:48px;height:48px" onclick="go('menu')">${I("back", 22)}</div><h1 style="font-size:25px">${o.head || ""}</h1></div>
  <div style="text-align:center;padding:34px 4px 14px"><div class="rg"><div class="rc">${CLK}</div></div><h1 style="font-size:30px;line-height:1.2;margin:28px 0 12px">${o.title || ""}</h1><p style="color:var(--mut);font-size:17px;line-height:1.55">${o.body || ""}</p></div>
  ${o.rows ? `<div class="card" style="text-align:center;padding:20px">${o.rows}</div>` : ""}
  <button class="btn" style="background:var(--card);border:1px solid var(--line);color:var(--tx);margin-top:8px;padding:18px" onclick="go('menu')">${t("tomenu")}</button>`;}
function fundsModal(need, bal) {const o = document.createElement("div");o.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,.7);z-index:30;display:flex;align-items:center;justify-content:center;padding:24px";
  o.innerHTML = `<div style="background:#101022;border:1px solid var(--line);border-radius:26px;padding:26px 22px;width:100%;max-width:340px;text-align:center"><div style="width:68px;height:68px;border-radius:50%;background:#3a1620;color:#ef4444;display:grid;place-items:center;margin:0 auto 14px">${I("wallet", 32)}</div><h2 style="font-size:22px;margin-bottom:12px">${t("nofunds_t")}</h2><div style="color:var(--mut)">${t("balance")}: <b style="color:var(--tx)">${fmt(bal)} ${t("cur")}</b></div><div style="color:var(--mut);margin-top:4px">${t("need_l")}: <b style="color:var(--tx)">${fmt(need)} ${t("cur")}</b></div><div class="flex" style="margin-top:20px"><button class="btn" style="background:var(--card2)" id="fc">${t("close")}</button><button class="btn" id="ft">${t("topup")}</button></div></div>`;
  o.querySelector("#fc").onclick = () => o.remove();o.querySelector("#ft").onclick = () => {o.remove();go("topup");};document.body.appendChild(o);}
const pendModal = () => modal(t("pend_title"), t("pend_body"), t("gotit"), () => go("hist"), '<span style="color:#f59e0b;display:grid">' + I("clock", 56) + '</span>', "#f59e0b24");
async function buy() {const g = S.game,bt = document.querySelector(".buy .btn");if (bt) bt.disabled = true;
  const r = await api("/api/order", { game: g.id, item: g.stars ? g.stars.id : S.sel, fields: S.fv, region: S.region, qty: S.qty, pid: Object.values(S.fv)[0], ack: !!(S.ack1 && S.ack2), reward: !!(S.reward && S.u.reward) });
  if ((r === null || r === void 0 ? void 0 : r.error) == "busy") return; // takroriy bosish: birinchi so'rov natijasi ko'rsatiladi
  if ((r === null || r === void 0 ? void 0 : r.error) == "pending") {if (bt) bt.disabled = false;return pendModal();}
  if ((r === null || r === void 0 ? void 0 : r.error) == "noid") {S.checked = false;S.nick = "";S.idmsg = "noid";return render();}
  if ((r === null || r === void 0 ? void 0 : r.error) == "noreward") {S.reward = false;await refreshMe();alert(t("rw_none"));return go("friends");}
  if ((r === null || r === void 0 ? void 0 : r.error) == "funds") {if (bt) bt.disabled = false;return fundsModal(r.need, r.balance);}
  if ((r === null || r === void 0 ? void 0 : r.error) == "closed") {if (bt) bt.disabled = false;return alert(pt("closed"));}
  if (r !== null && r !== void 0 && r.ok) {S.u.balance = r.balance;if (r.reward) {S.reward = false;refreshMe();}const rows = `<div class="lbl" style="text-align:center">${t("product_l")}</div><b style="font-size:19px">${esc(r.game)} · ${esc(r.item)}</b><div style="color:var(--mut);margin-top:6px">${r.nick ? esc(r.nick) + " · " : ""}${esc(Object.values(S.fv).join(" / "))}</div><div style="color:#8b7bff;font-weight:700;margin-top:6px">${r.reward ? t("rw_free") : fmt(r.price) + " " + t("cur")}</div>`;showRes({ head: t("res_wait"), title: t("ord_title"), body: t("ord_body"), rows });} else {if (bt) bt.disabled = false;alert(t("err") + (r && r.error ? " (" + r.error + ")" : " (net)"));}}
const CPY = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#8b7bff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle;margin-left:6px"><rect x="9" y="9" width="12" height="12" rx="2.5"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>';
const pi = (id) => `<img class="gimg" decoding="async" loading="lazy" src="${iu(id)}" onerror="this.style.display='none'">`;
function modal(title, body, btn, cb, icon, bg) {const o = document.createElement("div");o.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,.78);z-index:30;display:flex;align-items:center;justify-content:center;padding:20px";
  const ic = icon || '<svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="#22c993" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
  o.innerHTML = `<div style="background:var(--card);border:1px solid var(--line);border-radius:34px;padding:42px 28px 28px;width:100%;max-width:460px;text-align:center"><div style="width:124px;height:124px;border-radius:50%;background:${bg || "#22c99322"};display:grid;place-items:center;margin:0 auto 26px">${ic}</div><h2 style="font-size:28px;line-height:1.2;margin-bottom:14px">${title}</h2><p style="color:var(--mut);font-size:18px;line-height:1.5;margin-bottom:30px">${body}</p><button class="btn" style="padding:20px;font-size:19px">${btn}</button></div>`;
  o.querySelector("button").onclick = () => {o.remove();cb && cb();};document.body.appendChild(o);}
const rate = () => S.cat.rate || 0.108;
function toast(m) {const d = document.createElement("div");d.textContent = m;d.style.cssText = "position:fixed;top:70px;left:50%;transform:translateX(-50%);background:#22c993;color:#fff;padding:10px 18px;border-radius:14px;z-index:20;font-weight:700";document.body.appendChild(d);setTimeout(() => d.remove(), 1500);}
function cp(v) {var _navigator$clipboard2;(_navigator$clipboard2 = navigator.clipboard) === null || _navigator$clipboard2 === void 0 || _navigator$clipboard2.writeText(String(v).replace(/\s/g, ""));toast(t("copied"));}
function amtLim() {var _S$cat, _S$cat2;return [((_S$cat = S.cat) === null || _S$cat === void 0 ? void 0 : _S$cat.tmin) || 10, ((_S$cat2 = S.cat) === null || _S$cat2 === void 0 ? void 0 : _S$cat2.tmax) || 5000];}
function amtErr(raw) {const [mn, mx] = amtLim();let s = String(raw !== null && raw !== void 0 ? raw : "").trim().replace(",", ".");if (s === "") return "";if (!/^\d{1,9}(\.\d{1,2})?$/.test(s)) return t("amt_fmt");const v = +s;return v < mn || v > mx ? t("amt_range").replace("{min}", mn).replace("{max}", mx) : "";}
function topup() {var _S$raw;const a = S.amt || "",e = amtErr((_S$raw = S.raw) !== null && _S$raw !== void 0 ? _S$raw : a),bad = !!e;
  return `<h1 style="margin:10px 0 20px">${t("topup")}</h1><div class="lbl">${t("amount")}</div>
  <div class="grid3">${[10, 20, 50, 100, 200, 500].map((x) => `<div class="pk${a == x ? " on" : ""}" data-v="${x}" style="text-align:center" onclick="setAmt(${x})"><b>${x} ${t("cur")}</b></div>`).join("")}</div>
  <div class="ambox"><label class="amtit" for="amS" style="display:block">${t("amt_enter")}</label><div class="amin"><input id="amS" type="number" inputmode="decimal" placeholder="0" value="${a}" oninput="fromS()"><span>${t("cur")}</span></div><div id="amh" class="amh${bad ? " bad" : ""}">${e || t("amt_range").replace("{min}", amtLim()[0]).replace("{max}", amtLim()[1])}</div></div>
  <button class="btn" onclick="toMeth()">${t("continue")} →</button>`;}
function hiPk() {document.querySelectorAll(".pk[data-v]").forEach((e) => e.classList.toggle("on", +e.dataset.v === S.amt));const h = $("#amh");if (h) {var _S$raw2;const e = amtErr((_S$raw2 = S.raw) !== null && _S$raw2 !== void 0 ? _S$raw2 : S.amt);h.classList.toggle("bad", !!e);h.textContent = e || t("amt_range").replace("{min}", amtLim()[0]).replace("{max}", amtLim()[1]);}}
function setAmt(x) {S.amt = x;S.raw = String(x);$("#amS").value = x;hiPk();}
function fromS() {var _el$validity;const el = $("#amS");S.raw = (_el$validity = el.validity) !== null && _el$validity !== void 0 && _el$validity.badInput ? "x" : el.value;S.amt = +el.value || 0;hiPk();}
function toMeth() {var _S$raw3;const e = amtErr((_S$raw3 = S.raw) !== null && _S$raw3 !== void 0 ? _S$raw3 : S.amt) || (S.amt ? "" : amtErr("0"));if (e || !S.amt) return alert(e || t("amt_range").replace("{min}", amtLim()[0]).replace("{max}", amtLim()[1]));go("meth");}
function meth() {const rows = (S.cat.pay || []).map((m) => {const big = m.id == "dc";const amt = m.cur == "RUB" ? Math.round(S.amt / rate()) + " ₽" : fmt(S.amt) + " " + t("cur");
    return `<div class="card pm${big ? " big" : ""}" onclick="pickM('${m.id}')"><div class="flex" style="align-items:center"><div class="av" style="background:${m.color};position:relative">${pi(m.id)}${m.icon}</div><div><b>${m.name}</b><br><small>${t(m.type == "card" ? "bycard" : "byphone")}</small></div></div><div class="pmamt"><b>${amt}</b> ›</div></div>`;}).join("");
  return `<a style="color:#8b7bff;font-weight:600" onclick="go('topup')">‹ ${t("changeamt")}</a><div class="lbl" style="margin-top:18px">${t("paymethod")}</div>${rows || `<p style="color:var(--mut)">—</p>`}`;}
async function pickM(id) {const r = await api("/api/topup", { amount: S.amt, method: id });if ((r === null || r === void 0 ? void 0 : r.error) == "busy") return;if (r !== null && r !== void 0 && r.ok) {S.pay = r;S.file = null;go("pay");} else if ((r === null || r === void 0 ? void 0 : r.error) == "pending") pendModal();else if ((r === null || r === void 0 ? void 0 : r.error) == "range") alert(t("amt_range").replace("{min}", r.min).replace("{max}", r.max));else if ((r === null || r === void 0 ? void 0 : r.error) == "fmt") alert(t("amt_fmt"));else if ((r === null || r === void 0 ? void 0 : r.error) == "int") alert(t("amt_int"));else alert(t("err"));}
function payv() {const p = S.pay || {};
  return `<a style="color:#8b7bff;font-weight:600" onclick="go('meth')">‹ ${t("changemeth")}</a>
  <div class="card" style="margin-top:14px;text-align:center"><div class="lbl">${t("payto")}</div><div class="av" style="background:${p.color};border-radius:22px;width:96px;height:96px;margin:6px auto 14px;font-size:30px;position:relative">${pi(p.method)}${p.icon}</div>
  <h1 onclick="cp(S.pay.pay)" style="font-size:40px">${p.pay} <span style="color:#8b7bff;font-size:20px">${p.cur == "RUB" ? "₽" : t("cur")}</span> ${CPY}</h1><small style="color:var(--mut)">${t("tapcopy")}</small>
  <div class="card" style="margin:16px 0 0;text-align:left;background:var(--bg);display:flex;justify-content:space-between;align-items:center"><div><div class="lbl" style="margin:0 0 6px">${t(p.type == "card" ? "cardno" : "phoneno")}</div><b style="font-size:20px">${p.value}</b><br><small style="color:var(--mut)">${p.holder}</small></div><div class="av" style="background:var(--card2);border-radius:50%" onclick="cp(S.pay.value)">${CPY}</div></div></div>
  ${p.link ? `<button class="btn" style="margin-top:14px" onclick="openDC()">${ic("card", 18)}${t("dc_open")}</button><div style="text-align:center;color:var(--mut);font-size:13px;margin-top:8px">${t("dc_auto")}</div><div style="display:flex;gap:10px;align-items:flex-start;margin-top:12px;padding:10px 12px;background:var(--card2);border-radius:14px;color:var(--mut);font-size:12px;line-height:1.45;text-align:left"><span style="line-height:1;color:var(--prt)">${I("lock", 16)}</span><span>${t("dc_trust")}</span></div>` : ""}
  <div style="text-align:center;color:var(--mut);margin:18px 0 10px">— ${p.link ? t("dc_backup") : t("afterpay")} —</div>
  <div class="card"><b>${t("uploadrc")}</b><label style="display:block;margin-top:14px;border:2px dashed var(--line);border-radius:18px;padding:26px;text-align:center;color:var(--mut)"><input type="file" accept="image/jpeg,image/png" style="display:none" onchange="pickF(this)">${S.file ? `<img src="${S.prev}" style="max-width:100%;max-height:260px;border-radius:12px;display:block;margin:0 auto 10px"><small>✓ ${t("tapchange")}</small>` : `<span style="display:grid;place-items:center;color:var(--prt);margin-bottom:8px">${I("camera", 30)}</span><b>${t("photo")}</b><br><small>JPG, PNG — 5MB</small>`}</label></div>
  <button class="btn" id="rcbtn" ${S.file ? "" : "disabled"} onclick="sendRc()">${t("sendconfirm")}</button>`;}
function openDC() {var _S$pay, _window$Telegram2;const u = (_S$pay = S.pay) === null || _S$pay === void 0 ? void 0 : _S$pay.link;if (!u) return;const w = (_window$Telegram2 = window.Telegram) === null || _window$Telegram2 === void 0 ? void 0 : _window$Telegram2.WebApp;try {w !== null && w !== void 0 && w.openLink ? w.openLink(u) : window.open(u, "_blank");} catch (e) {window.open(u, "_blank");}}
function pickF(el) {const f = el.files[0];if (!f) return;if (f.size > 5 * 1024 * 1024) return alert("5MB");if (S.prev) URL.revokeObjectURL(S.prev);S.prev = URL.createObjectURL(f);S.file = f;render();}
async function toJpeg(f) {
  const K = 1280,out = (src, w, h) => {const k = Math.min(1, K / Math.max(w, h)),c = document.createElement("canvas");c.width = Math.round(w * k);c.height = Math.round(h * k);c.getContext("2d").drawImage(src, 0, 0, c.width, c.height);return c.toDataURL("image/jpeg", .8);};
  if (window.createImageBitmap) {try {const bm = await createImageBitmap(f);const r = out(bm, bm.width, bm.height);bm.close && bm.close();return r;} catch (e) {}}
  return new Promise((ok, no) => {const u = URL.createObjectURL(f),im = new Image();im.onload = () => {try {ok(out(im, im.width, im.height));} catch (e) {no(e);} finally {URL.revokeObjectURL(u);}};im.onerror = no;im.src = u;});}
async function sendRc() {const b = document.getElementById("rcbtn");if (!b || b.disabled || !S.file) return;const lab = b.textContent;b.disabled = true;b.textContent = t("sending");
  const fail = () => {b.disabled = false;b.textContent = lab;};
  try {const img = await toJpeg(S.file);const r = await api("/api/receipt", { amount: S.pay.amount, method: S.pay.method, image: img });
    if ((r === null || r === void 0 ? void 0 : r.error) == "busy") return;
    if (r !== null && r !== void 0 && r.ok) {const p = S.pay || {};S.file = null;S.amt = 0;showRes({ head: t("res_wait"), title: t("rcpt_title"), body: t("rcpt_sent").replace("{a}", "<b>" + p.amount + " " + t("cur") + "</b>"), rows: `<div class="lbl" style="text-align:center">${t("paymethod_l")}</div><b style="font-size:20px">${esc(p.name || "")}</b><div style="color:#8b7bff;font-weight:700;margin-top:6px">${p.amount} ${t("cur")}</div>` });} else if ((r === null || r === void 0 ? void 0 : r.error) == "pending") {pendModal();fail();} else if ((r === null || r === void 0 ? void 0 : r.error) == "dup") {alert(t("dup_rcpt"));fail();} else {alert(t("err"));fail();}} catch (e) {alert(t("err"));fail();}}
const esc = (s) => String(s !== null && s !== void 0 ? s : "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
function openReviews() {S.rf = { s: 0, g: "", o: "new" };go("rev");}
let _rh = null,_rx = 0,_ry = 0,_rt = 0;
function rvHold(e, id) {if (!S.u.admin) return;if (e.type == "mousedown" && Date.now() - _rt < 1200) return;if (e.type == "touchstart") _rt = Date.now();rvCancel();const p = e.touches && e.touches[0] || e,el = e.currentTarget;_rx = p.clientX;_ry = p.clientY;el.classList.add("hold");_rh = { el, t: setTimeout(() => {var _tg$HapticFeedback;_rh = null;el.classList.remove("hold");tg === null || tg === void 0 || (_tg$HapticFeedback = tg.HapticFeedback) === null || _tg$HapticFeedback === void 0 || _tg$HapticFeedback.notificationOccurred("warning");rvDel(id);}, 3000) };}
function rvMove(e) {if (!_rh) return;const p = e.touches && e.touches[0] || e;if (Math.abs(p.clientX - _rx) > 12 || Math.abs(p.clientY - _ry) > 12) rvCancel();}
function rvEnd() {_rt = Date.now();rvCancel();}
function rvCancel() {if (_rh) {clearTimeout(_rh.t);_rh.el.classList.remove("hold");_rh = null;}}
window.addEventListener("scroll", rvCancel, true);
async function rvDel(id) {const r = await api("/api/admin/review/delete", { id });if (r && r.ok) {const n = await api("/api/reviews");if (n && n.items) S.rv = n;await refreshMe();toast("O'chirildi 🗑");render();} else alert(t("err"));}
function setRf(k, v) {S.rf[k] = v;render();}
function rev() {const R = S.rv || { items: [], dist: {}, count: 0, avg: 0 },f = S.rf || { s: 0, g: "", o: "new" },d = R.dist || {};
  const bars = [5, 4, 3, 2, 1].map((n) => {const p = R.count ? Math.round((d[n] || 0) * 100 / R.count) : 0;return `<div class="flex" style="align-items:center;gap:8px;margin:5px 0;font-size:13px;color:var(--mut)"><span style="width:10px">${n}</span><span style="color:#facc15">★</span><div style="flex:1;height:8px;border-radius:8px;background:var(--card2)"><div style="width:${p}%;height:100%;border-radius:8px;background:#facc15"></div></div><span style="width:36px;text-align:right">${p}%</span></div>`;}).join("");
  let it = R.items.filter((x) => (!f.s || x.stars == f.s) && (!f.g || x.game == f.g));
  if (f.o == "best") it = [...it].sort((a, b) => b.stars - a.stars);if (f.o == "worst") it = [...it].sort((a, b) => a.stars - b.stars);
  const games = [...new Set(R.items.map((x) => x.game).filter(Boolean))];
  const chip = (on, fn, txt) => `<a class="${on ? "on" : ""}" style="white-space:nowrap" onclick="${fn}">${txt}</a>`;
  const c1 = [chip(!f.s, "setRf('s',0)", t("all")), ...[5, 4, 3, 2, 1].map((n) => chip(f.s == n, `setRf('s',${n})`, `${n} ★ ${d[n] || 0}`))].join("");
  const c2 = games.map((g) => chip(f.g == g, `setRf('g','${f.g == g ? "" : g}')`, `${gic(g)}${esc(g.replace(/\s/g, ""))} ${R.items.filter((x) => x.game == g).length}`)).join("");
  const adm = !!S.u.admin,cards = it.map((x) => `<div class="card${adm ? " rvadm" : ""}"${adm ? ` ontouchstart="rvHold(event,${x.id})" ontouchmove="rvMove(event)" ontouchend="rvEnd()" ontouchcancel="rvCancel()" onmousedown="rvHold(event,${x.id})" onmousemove="rvMove(event)" onmouseup="rvCancel()" onmouseleave="rvCancel()" oncontextmenu="return false"` : ""}><div class="flex" style="align-items:center"><div class="av" style="position:relative;background:hsl(${x.id * 47 % 360} 55% 42%)">${esc((x.name || "?")[0].toUpperCase())}${avi(x.av)}</div><div style="flex:1"><b>${esc(x.name)}</b><br><span style="color:#facc15;font-size:15px">${"★".repeat(x.stars)}<span style="color:var(--line)">${"★".repeat(5 - x.stars)}</span></span> <small style="background:var(--card2);color:var(--mut);padding:2px 8px;border-radius:8px;font-weight:700">${gic(x.game)}${esc(x.game.replace(/\s/g, ""))}</small></div><small style="color:var(--mut)">${x.date}</small></div><div style="color:var(--mut);margin-top:10px">🛒 ${esc(x.item)}</div>${x.text ? `<p style="margin-top:8px;line-height:1.4">${esc(x.text)}</p>` : ""}${x.reply ? `<div style="margin-top:10px;border-left:3px solid var(--pr);background:var(--bg);border-radius:10px;padding:10px 12px"><small style="color:#8b7bff;font-weight:700">🛡 Diavex Shop</small><br>${esc(x.reply)}</div>` : ""}</div>`).join("");
  return `<h1 style="margin:10px 0 16px">${t("reviews")} <small style="color:var(--mut);font-size:16px">${R.count}</small></h1>${adm ? `<div style="margin:-8px 0 12px;color:var(--mut);font-size:13px">🛡 Admin: bahoni o'chirish uchun kartani 3 soniya bosib turing</div>` : ""}
  <div class="card flex" style="align-items:center"><div style="text-align:center;padding:0 12px"><div style="font-size:52px;font-weight:800">${R.count ? R.avg.toFixed(1) : "—"}</div><div style="color:#facc15">★★★★★</div><small style="color:var(--mut)">${R.count} ${t("ratings_n")}</small></div><div style="flex:1">${bars}</div></div>
  <div class="reg" style="margin-bottom:10px">${c1}</div>${c2 ? `<div class="reg" style="margin-bottom:10px">${c2}</div>` : ""}
  <div class="seg" style="margin-top:6px">${[["new", "newest"], ["best", "best"], ["worst", "worst"]].map(([k, n]) => `<a class="${f.o == k ? "on" : ""}" onclick="setRf('o','${k}')">${t(n)}</a>`).join("")}</div>
  ${cards || `<p style="color:var(--mut);text-align:center;margin-top:40px">${t("noreviews")}</p>`}`;}
const P = {
  send: '<path d="M21 3L10.5 13.5"/><path d="M21 3l-6.5 18-4-7.5L3 9.500z"/>',
  headset: '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="13" width="4.500" height="6" rx="2"/><rect x="16.500" y="13" width="4.500" height="6" rx="2"/><path d="M19 19c0 1.500-2 2.500-5 2.500"/>',
  chart: '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20V13"/><path d="M4 20h16"/>',
  home: '<path d="M3.5 11.2L12 4l8.5 7.2"/><path d="M5.5 9.8V19a1 1 0 0 0 1 1H10v-5.2h4V20h3.5a1 1 0 0 0 1-1V9.8"/>',
  grid: '<rect x="4" y="4" width="6.5" height="6.5" rx="1.6"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.6"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.6"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.6"/>',
  hist: '<path d="M3.5 12a8.5 8.5 0 1 0 2.6-6.1"/><path d="M3.5 4.5v4.8h4.8"/><path d="M12 7.5V12l3 1.8"/>',
  users: '<circle cx="9" cy="8" r="3.4"/><path d="M2.8 20c0-3.5 2.8-5.8 6.2-5.8s6.2 2.3 6.2 5.8"/><circle cx="17.3" cy="9" r="2.6"/><path d="M17.8 14.3c2.4.3 3.9 2 3.9 4.7"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4.5 21c0-4 3.4-6.5 7.5-6.5s7.5 2.5 7.5 6.5"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 3.9 5.6 3.9 9S14.6 18.4 12 21c-2.6-2.6-3.9-5.6-3.9-9S9.4 5.6 12 3z"/>',
  moon: '<path d="M20 14.5A8 8 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>',
  bell: '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15z"/><path d="M10 21h4"/>',
  chat: '<path d="M20 12a8 8 0 0 1-11.6 7.1L4 20l1-4A8 8 0 1 1 20 12z"/><path d="M8.5 10.2h7M8.5 13.8h4.5"/>',
  star: '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z"/>',
  shield: '<path d="M12 3l7.5 3v5.5c0 4.6-3.1 8-7.5 9.5-4.4-1.5-7.5-4.9-7.5-9.5V6z"/><path d="M9 12l2.2 2.2L15.5 10"/>',
  uplus: '<circle cx="10" cy="8" r="3.6"/><path d="M3.5 20c0-3.7 2.9-6 6.5-6 1.3 0 2.5.3 3.5.9"/><path d="M18 14v6M15 17h6"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  chev: '<path d="M9 6l6 6-6 6"/>',
  up: '<path d="M12 19V5M5.5 11.5L12 5l6.5 6.5"/>',
  down: '<path d="M12 5v14M5.5 12.5L12 19l6.5-6.5"/>',
  refresh: '<path d="M20 11A8 8 0 0 0 5.6 6.8L4 8.5"/><path d="M4 4v4.5h4.5"/><path d="M4 13a8 8 0 0 0 14.4 4.2l1.6-1.7"/><path d="M20 20v-4.5h-4.5"/>',
  tup: '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
  tdn: '<path d="M3 7l6 6 4-4 8 8"/><path d="M15 17h6v-6"/>',
  copy: '<rect x="9" y="9" width="12" height="12" rx="2.5"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/>',
  back: '<path d="M15 6l-6 6 6 6"/>',
  tools: '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/>',
  trophy: '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H5.5a1 1 0 0 0-1 1c0 2 1.5 3.5 3.5 4M16 6h2.5a1 1 0 0 1 1 1c0 2-1.500 3.5-3.5 4M12 13v4M8.5 20h7M10 17h4"/>',
  pad: '<rect x="2.5" y="7" width="19" height="11" rx="5.5"/><path d="M7.5 10.5v4M5.5 12.5h4M15.5 11.5h.01M18 13.8h.01"/>',
  pct: '<path d="M6 18L18 6"/><circle cx="7.5" cy="7.5" r="2.5"/><circle cx="16.5" cy="16.5" r="2.5"/>',
  lock: '<rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/>',
  phone: '<rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
  ban: '<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/>',
  gift: '<rect x="3.5" y="8.5" width="17" height="4" rx="1"/><path d="M5 12.5V20h14v-7.5M12 8.5V20M12 8.5C10 8.5 8 7.5 8 6a2 2 0 0 1 4 0M12 8.5c2 0 4-1 4-2.5a2 2 0 0 0-4 0"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  card: '<rect x="2.5" y="5.5" width="19" height="13" rx="2.5"/><path d="M2.5 10h19M6 15h3"/>',
  camera: '<path d="M4 8.5A1.5 1.5 0 0 1 5.5 7H8l1.5-2h5L16 7h2.5A1.5 1.5 0 0 1 20 8.5v9a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5z"/><circle cx="12" cy="13" r="3.5"/>',
  alert: '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17h.01"/>',
  wallet: '<path d="M4 7.5A2.5 2.5 0 0 1 6.5 5H18v3"/><rect x="3.5" y="8" width="17" height="11.5" rx="2.5"/><path d="M16 13.8h2.2"/>'
};
const ic = (k, w = 16) => `<span class="ico-sm">${I(k, w)}</span>`;
const rstars = (a) => {const r = Math.round(a || 0);return `<span class="stars"><b>${"★".repeat(r)}</b><s>${"★".repeat(5 - r)}</s></span>`;};
const I = (k, w = 24) => `<svg width="${w}" height="${w}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${P[k]}</svg>`;
const ini = (s) => esc([...String(s || "?")][0] || "?");
const gic = (n) => {const id = gid(n);return id ? `<img src="${iu(id)}" style="width:16px;height:16px;border-radius:5px;vertical-align:-3px;margin-right:4px;object-fit:cover" onerror="this.remove()">` : "🎮 ";};
const avi = (u, i) => u ? `<img class="gimg" decoding="async" loading="lazy" src="${u}" onerror="this.remove()">` : "";
const gid = (n) => {const g = (S.cat.games || []).find((x) => x.name == n);return g ? g.id : "";};
const ST = { done: "st_done", pending: "st_wait", processing: "st_wait", cancelled: "st_cancel" };
function setH(k, v) {S[k] = v;render();}
async function refreshHist() {const r = await api("/api/history");if (r && !r.error) {S.hist = r;S.histAt = new Date();render();} else toast(t("err"));}
const admBack = (to, title) => `<div class="flex" style="align-items:center;gap:14px;margin:6px 0 16px"><div class="av" style="background:var(--card);border:1px solid var(--line);color:var(--tx);width:48px;height:48px" onclick="go('${to}')">${I("back", 22)}</div><h1 style="font-size:24px">${title}</h1></div>`;
async function admOpen(stay, to) {to = to || "adm";const had = !!S.adm;if (!stay && had) go(to);const r = await api("/api/admin/games");if (!(r && r.ok)) return alert(t("err"));S.adm = r;if (S.u.tenant) tnLoad();else abLoad();
  if (!stay && !had) return go(to);if (S.view == "adm" || S.view == "adgs") {const y = scrollY;render();scrollTo(0, y);}} // stay: foydalanuvchi boshqa sahifaga o'tib ketgan bo'lsa, uni qaytarib olib kirmaymiz
const admRow = (g, i) => `<div class="card gr" style="${g.hidden ? "opacity:.55" : ""}" onclick="admGame(${i})"><div class="av" style="width:56px;height:56px;background:${esc(g.color)};border-radius:14px;position:relative;flex:none">${esc(g.icon)}${pi(g.id)}</div><div style="flex:1;min-width:0"><b style="font-size:17px">${esc(g.name)}</b><br><small style="color:var(--mut);font-size:13px">${g.count} ta mahsulot · ${g.hidden ? "<span style=\"color:#f87171\">yashirin</span>" : "<span style=\"color:#22c993\">ko'rinadi</span>"}</small></div>${S.u.tenant ? "" : `<div class="sw ${g.hidden ? "off" : ""}" onclick="event.stopPropagation();admVis(${i})" title="Mijozga ko'rsatish / yashirish"></div>`}</div>`;
function adgs() {const A = S.adm || { games: [], settings: {} };
  const all = A.games.map((g, i) => [g, i]),L = (s) => all.filter((x) => (x[0].src || "dx") == s);
  const card = (s, ti, sub, ic, cl) => {const l = L(s),v = l.filter((x) => !x[0].hidden).length;return `<div class="card gr" onclick="S.asrc='${s}';render();scrollTo(0,0)" style="margin-bottom:12px"><div class="av" style="width:64px;height:64px;background:${cl};border-radius:16px;flex:none;font-size:28px">${ic}</div><div style="flex:1;min-width:0"><b style="font-size:19px">${ti}</b><br><small style="color:var(--mut);font-size:14px">${l.length} ta o'yin · ${v} ta ko'rinadi</small><br><small style="color:var(--mut);font-size:12px">${sub}</small></div><span style="font-size:22px;color:var(--mut)">›</span></div>`;};
  const sr = S.asrc;
  if (sr == "dx" || sr == "az") {const l = L(sr);return `<div class="adm-wrap"><div class="flex" style="align-items:center;gap:14px;margin:6px 0 16px"><div class="av" style="background:var(--card);border:1px solid var(--line);color:var(--tx);width:48px;height:48px" onclick="S.asrc=null;render()">${I("back", 22)}</div><h1 style="font-size:24px">${sr == "az" ? "ALMAZ TJ" : "DONATIX"}</h1></div>${l.length ? l.map((x) => admRow(...x)).join("") : `<p style="color:var(--mut)">O'yinlar yo'q.</p>`}</div>`;}
  return `<div class="adm-wrap">` + admBack("adm", "🎮 O'yinlar") + card("dx", "DONATIX", "Mobile Legends, Telegram va boshqalar", "🟦", "#1f2a3a") + card("az", "ALMAZ TJ", "Free Fire, PUBG, FC Mobile, Roblox, Steam...", "🟩", "#1f3a2e") + `</div>`;}
function adm() {const A = S.adm || { games: [], settings: {} };
  const nd = A.games.filter((g) => (g.src || "dx") == "dx").length,na = A.games.filter((g) => g.src == "az").length;
  return `<div class="adm-wrap">` + admBack("set", "🛠 Admin panel") + `${S.u.tenant ? tnCard() : `<div class="card"><div class="lbl" style="margin-top:0">UMUMIY SOZLAMALAR</div><div class="flex"><div style="flex:1"><small style="color:var(--mut)">Ustama, %</small><input id="a_mk" type="number" step="0.5" value="${A.settings.markup}"></div><div style="flex:1"><small style="color:var(--mut)">1 USD = ? TJS</small><input id="a_rt" type="number" step="0.01" value="${A.settings.usd_tjs}"></div></div><small style="color:var(--mut);display:block;margin:10px 0">Ustama Donatix va Almaz TJ narxlariga qo'llanadi, kurs faqat Donatix uchun. Qo'lda o'zgartirilgan narxlarga ta'sir qilmaydi. Qo'lda o'zgartirilgan narxlarga ta'sir qilmaydi.</small><button class="btn" onclick="admSaveSet()">Saqlash</button></div>`}
  <div class="lbl">KATALOG</div><div class="card gr" onclick="S.asrc=null;go('adgs')" style="margin-bottom:10px"><div class="av" style="width:64px;height:64px;background:#1f2a3a;color:#60a5fa;border-radius:16px;flex:none;font-size:28px">🎮</div><div style="flex:1;min-width:0"><b style="font-size:18px">O'yinlar</b><br><small style="color:var(--mut);font-size:14px">Donatix: ${nd} ta · Almaz TJ: ${na} ta</small></div><span style="font-size:22px;color:var(--mut)">›</span></div>
  <div class="lbl">BOSHQARUV</div>${S.u.tenant ? "" : abCard()}<div class="card gr" onclick="admTop()" style="margin-bottom:10px"><div class="av" style="width:64px;height:64px;background:#1f2a3a;color:#60a5fa;border-radius:16px;flex:none;font-size:28px">💳</div><div style="flex:1;min-width:0"><b style="font-size:18px">To'ldirishlar</b><br><small style="color:var(--mut)">Bugungi to'lovlar, takroriylarni topish</small></div><span style="font-size:22px;color:var(--mut)">›</span></div><div class="card gr" onclick="go('ads')" style="margin-bottom:10px"><div class="av" style="width:64px;height:64px;background:#1f3a2e;color:#4ade80;border-radius:16px;flex:none">${I("chart", 30)}</div><div style="flex:1;min-width:0"><b style="font-size:18px">Statistika</b><br><small style="color:var(--mut);font-size:14px">Daromad, buyurtmalar, Excel eksport</small></div><span style="color:var(--mut)">›</span></div>
  <div class="card gr" onclick="go('ada')" style="margin-bottom:10px"><div class="av" style="width:64px;height:64px;background:#3a1f1f;color:#f87171;border-radius:16px;flex:none">🚨</div><div style="flex:1;min-width:0"><b style="font-size:18px">Shubhali faoliyat</b><br><small style="color:var(--mut);font-size:14px">Avtomatik aniqlangan xavfli mijozlar</small></div><span style="color:var(--mut)">›</span></div>
  <div class="card gr" onclick="admPromoOpen()" style="margin-bottom:10px"><div class="av" style="width:64px;height:64px;background:#3a3320;color:#fbbf24;border-radius:16px;flex:none">🎁</div><div style="flex:1;min-width:0"><b style="font-size:18px">Promokodlar</b><br><small style="color:var(--mut);font-size:14px">Kod yaratish: balansga sovg'a summa</small></div><span style="color:var(--mut)">›</span></div>
  <div class="card gr" onclick="go('adb')" style="margin-bottom:10px"><div class="av" style="width:64px;height:64px;background:#1f2a3a;color:#60a5fa;border-radius:16px;flex:none">📢</div><div style="flex:1;min-width:0"><b style="font-size:18px">Hammaga xabar</b><br><small style="color:var(--mut);font-size:14px">Barcha mijozlarga bir vaqtda yuborish</small></div><span style="color:var(--mut)">›</span></div>
  <div class="card gr" onclick="admUsers(true)"><div class="av" style="width:64px;height:64px;background:#2a2150;color:#a78bfa;border-radius:16px;flex:none">${I("users", 30)}</div><div style="flex:1;min-width:0"><b style="font-size:18px">Mijozlar ro'yxati</b><br><small style="color:var(--mut);font-size:14px">Barcha ma'lumotlar, balans, telefon, qulflash</small></div><span style="color:var(--mut)">›</span></div></div>`;}

// ---------- ADMIN: MIJOZLAR ----------
const AU0 = () => ({ q: "", sort: "new", flt: "", users: [], stats: {} });
async function admUsers(reset) {if (reset || !S.au) S.au = AU0();const A = S.au;const r = await api(`/api/admin/users?q=${encodeURIComponent(A.q)}&sort=${A.sort}&flt=${A.flt}`);if (!(r && r.ok)) return alert(t("err"));Object.assign(A, { users: r.users, stats: r.stats, shown: r.shown });if (S.view == "adu") {const y = scrollY;render();scrollTo(0, y);} else go("adu");}
function auSet(k, v) {S.au[k] = v;admUsers();}
const stBox = (l, v, c) => `<div style="flex:1;min-width:130px;background:#ffffff0d;border:1px solid #ffffff14;border-radius:18px;padding:12px 14px"><small style="color:var(--mut);font-weight:700;letter-spacing:.04em">${l}</small><div style="font-size:21px;font-weight:800;margin-top:4px;color:${c || "var(--tx)"}">${v}</div></div>`;
const uav = (x, sz) => `<div class="av" style="position:relative;flex:none;width:${sz}px;height:${sz}px;background:hsl(${((x.name || "?").charCodeAt(0) || 0) * 37 % 360} 55% 42%)">${ini(x.name)}${avi(x.av)}</div>`;
// ---------- ADMIN PANEL: STATISTIKA ----------
const AS0 = () => ({ period: "7", data: null });
async function admStats(reset) {if (reset || !S.as) S.as = AS0();const A = S.as;const r = await api("/api/admin/stats?period=" + A.period);if (r && r.ok) {A.data = r;render();} else alert(t("err"));}
function asSet(p) {S.as.period = p;admStats();}
function ads() {const A = S.as || AS0();if (!A.data) {admStats(true);return admBack("adm", "📊 Statistika") + skel("cards", 4);}
  const d = A.data,seg = `<div class="seg" style="margin:0 0 14px">${[["7", "7 kun"], ["30", "30 kun"], ["all", "Hammasi"]].map(([v, n]) => `<a class="${A.period == v ? "on" : ""}" onclick="asSet('${v}')">${n}</a>`).join("")}</div>`;
  const max = Math.max(1, ...d.chart.map((x) => x.s));
  const bars = d.chart.map((x) => `<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0"><div style="width:100%;max-width:22px;height:${Math.max(3, Math.round(x.s / max * 90))}px;background:linear-gradient(180deg,#8b7bff,#5c4dd6);border-radius:5px 5px 0 0" title="${x.d}: ${fmt(x.s)} c."></div><small style="color:var(--mut);font-size:10px">${x.d.split("-")[1]}</small></div>`).join("");
  const topg = d.top_games.length ? d.top_games.map((g, i) => `<div class="rk"><div style="width:30px;text-align:center;font-weight:800;color:var(--mut)">${i + 1}</div><div style="flex:1"><b>${esc(g.name)}</b><br><small style="color:var(--mut)">${g.orders} ta buyurtma</small></div><b>${fmt(g.revenue)} c.</b></div>`).join("") : `<p style="color:var(--mut);text-align:center">Ma'lumot yo'q</p>`;
  return admBack("adm", "📊 Statistika") + seg +
  `<div class="flex" style="flex-wrap:wrap;gap:10px;margin-bottom:14px">${stBox("BUGUN", fmt(d.today.revenue) + " c.", "#4ade80")}${stBox("BUGUNGI BUYURTMA", d.today.orders)}${stBox("TANLANGAN DAVR", fmt(d.period.revenue) + " c.", "#4ade80")}${stBox("JAMI (hammasi)", fmt(d.all_time.revenue) + " c.")}${stBox("KUTILAYOTGAN BUYURTMA", d.pending_orders, d.pending_orders ? "#f59e0b" : null)}${stBox("KUTILAYOTGAN TO'LOV", d.pending_topups, d.pending_topups ? "#f59e0b" : null)}${stBox("MIJOZLAR", d.users.total)}${stBox("YANGI MIJOZ", d.users.new, "#4ade80")}</div>
  <div class="lbl">KUNLIK DAROMAD (bajarilgan buyurtmalar)</div><div class="card" style="display:flex;align-items:flex-end;gap:4px;height:130px;padding:12px 10px 8px">${bars}</div>
  <div class="lbl">ENG KO'P SOTILGAN O'YINLAR</div><div class="card">${topg}</div>
  <div class="lbl">EKSPORT</div><div class="card" style="display:flex;gap:8px;flex-wrap:wrap">
    <button class="btn" style="flex:1;min-width:120px" onclick="admExport('7')">📥 7 kun</button>
    <button class="btn" style="flex:1;min-width:120px" onclick="admExport('30')">📥 30 kun</button>
    <button class="btn" style="flex:1;min-width:120px;background:#3b3399" onclick="admExport('all')">📥 Hammasi</button>
  </div><p style="color:var(--mut);font-size:13px;text-align:center;margin-top:8px">Fayl Telegram botdagi shaxsiy chatingizga yuboriladi. Har Dushanba ertalab o'tgan haftalik hisobot avtomatik yuboriladi.</p>
  `;}
async function admExport(period) {toast("Tayyorlanmoqda...");const r = await api("/api/admin/export", { period });if (r && r.ok) toast("✅ Botdagi chatingizga yuborildi");else alert(r && r.msg || t("err"));}

// ---------- ADMIN PANEL: SHUBHALI FAOLIYAT ----------
async function admAlerts(reset) {const r = await api("/api/admin/alerts");if (r && r.ok) {S.ada = r;render();} else if (reset) alert(t("err"));}
function ada() {if (!S.ada) {admAlerts(true);return admBack("adm", "🚨 Shubhali faoliyat") + skel("cards", 4);}
  const a = S.ada.alerts;
  const rows = a.length ? a.map((x) => `<div class="card" style="margin-bottom:10px;${x.seen ? "opacity:.55" : "border-color:#f8717155"}"><div class="flex" style="justify-content:space-between;align-items:flex-start;gap:10px">
    <div style="flex:1;min-width:0"><b>${x.blocked ? "🔒 " : ""}${esc(x.name || "Noma'lum")}</b> ${x.username ? `<span style="color:var(--mut)">@${esc(x.username)}</span>` : ""}<br><small style="color:var(--mut)">ID: ${x.uid} · ${esc(x.ts)}</small><p style="margin:8px 0 0;color:#fca5a5">⚠️ ${esc(x.detail)}</p></div></div>
    <div class="flex" style="gap:8px;margin-top:10px"><button class="btn" style="flex:1;padding:10px;font-size:14px" onclick="admUser(${x.uid})">👤 Profil</button>${x.seen ? "" : `<button class="btn" style="flex:1;padding:10px;font-size:14px;background:#2a2150" onclick="admAlertSeen(${x.id})">✓ Ko'rildi</button>`}</div></div>`).join("") :
  `<p style="text-align:center;color:var(--mut);margin-top:40px">Hozircha shubhali faoliyat yo'q 👍</p>`;
  return admBack("adm", "🚨 Shubhali faoliyat") + `<p style="color:var(--mut);font-size:13px;margin:-8px 0 16px">Yangi mijozning katta xaridi yoki qisqa vaqtda juda ko'p buyurtma berishi avtomatik aniqlanadi.</p>${rows}`;}
async function admAlertSeen(id) {const r = await api("/api/admin/alerts/seen", { id });if (r && r.ok) admAlerts();}

// ---------- ADMIN PANEL: HAMMAGA XABAR ----------
function adb() {
  return admBack("adm", "📢 Hammaga xabar") + `<p style="color:var(--mut);font-size:13px;margin:-8px 0 16px">HTML teglar ishlaydi: &lt;b&gt;qalin&lt;/b&gt;, &lt;i&gt;qiya&lt;/i&gt;. Avval o'zingizga sinab ko'ring.</p>
  <textarea id="bc_text" rows="7" placeholder="Xabar matni..." style="width:100%;background:var(--bg);border:1px solid var(--line);border-radius:16px;padding:14px;color:var(--tx);font-size:15px;resize:vertical;font-family:inherit"></textarea>
  <label class="flex" style="gap:8px;align-items:center;margin:12px 0;color:var(--mut);font-size:14px"><input type="checkbox" id="bc_blocked" style="width:auto"> Qulflangan mijozlarga ham yuborilsin</label>
  <div class="flex" style="gap:8px"><button class="btn" style="background:#2a2150" onclick="bcTest()">🔍 O'zimga sinab ko'rish</button><button class="btn" onclick="bcSend()">📢 Hammaga yuborish</button></div>
  <div id="bc_msg" style="margin-top:12px;text-align:center"></div>
  <div id="bc_prog"></div>`;}
async function bcTest() {const text = $("#bc_text").value.trim();if (!text) return;const r = await api("/api/admin/broadcast", { text, test: true });$("#bc_msg").innerHTML = r && r.ok ? `<span style="color:#4ade80">✅ O'zingizning Telegram chatingizga yuborildi, tekshiring</span>` : `<span style="color:#f87171">${esc(r && r.msg || t("err"))}</span>`;}
async function bcSend() {
  const text = $("#bc_text").value.trim();if (!text) return;
  const n = S.au && S.au.stats && S.au.stats.total || "barcha";
  const go2 = async (ok) => {if (!ok) return;
    const r = await api("/api/admin/broadcast", { text, include_blocked: $("#bc_blocked").checked });
    if (r && r.ok) {$("#bc_msg").innerHTML = `<span style="color:#4ade80">🚀 Yuborilmoqda: ${r.total} ta mijozga...</span>`;bcPoll();} else
    $("#bc_msg").innerHTML = `<span style="color:#f87171">${esc(r && r.msg || t("err"))}</span>`;};
  const msg = `Taxminan ${n} ta mijozga xabar yuborilsinmi? Buni bekor qilib bo'lmaydi.`;
  if (tg && tg.showConfirm) tg.showConfirm(msg, go2);else go2(confirm(msg));}
async function bcPoll() {const r = await api("/api/admin/broadcast/status");if (!r) return;
  $("#bc_prog").innerHTML = `<div class="card" style="margin-top:10px"><div class="flex" style="justify-content:space-between"><span>Yuborildi: ${r.sent}/${r.total}</span><span style="color:#f87171">Xato: ${r.failed}</span></div><div style="height:8px;background:var(--line);border-radius:4px;margin-top:8px;overflow:hidden"><div style="height:100%;width:${r.total ? Math.round((r.sent + r.failed) / r.total * 100) : 0}%;background:#60a5fa"></div></div></div>`;
  if (r.running) setTimeout(bcPoll, 1500);else if (r.total) $("#bc_msg").innerHTML = `<span style="color:#4ade80">✅ Tugadi: ${r.sent} ta yetib bordi, ${r.failed} ta yetmadi</span>`;}

function adu() {const A = S.au || AU0(),st = A.stats || {};
  const seg = (k, arr) => `<div class="seg" style="margin:0 0 12px">${arr.map(([v, n]) => `<a class="${A[k] == v ? "on" : ""}" onclick="auSet('${k}','${v}')">${n}</a>`).join("")}</div>`;
  const rows = (A.users || []).map((x) => `<div class="rk" style="${x.blocked || x.frozen ? "opacity:.6;border-color:#f8717155" : ""}" onclick="admUser(${x.id})">${uav(x, 52)}<div style="flex:1;min-width:0"><b class="tr">${x.blocked ? "🔒 " : x.frozen ? "🧊 " : ""}${esc(x.name || "—")}</b><br><small style="color:var(--mut)">${x.username ? "@" + esc(x.username) : "username yo'q"} · ${esc(x.phone || "📵 raqamsiz")}</small></div><div style="text-align:right;flex:none"><b>${fmt(x.balance)}</b><br><small style="color:var(--mut)">${x.oc} ta xarid</small></div></div>`).join("");
  return `<div class="adm-wrap">` + admBack("adm", "👥 Mijozlar") + `<div class="flex" style="flex-wrap:wrap;gap:10px;margin-bottom:14px">${stBox("JAMI MIJOZ", st.total || 0)}${stBox("UMUMIY BALANS", fmt(st.balance || 0) + " c.", "#22c993")}${stBox("TELEFON BERGAN", (st.phones || 0) + " / " + (st.total || 0))}${stBox("QULFLANGAN", st.blocked || 0, "#f87171")}</div>
  <div class="flex" style="gap:8px;margin-bottom:12px"><input id="au_q" placeholder="Ism, @username, ID yoki telefon" value="${esc(A.q)}" style="flex:1" onkeydown="if(event.key=='Enter')auSet('q',this.value.trim())"><button class="btn" style="width:auto;padding:0 18px" onclick="auSet('q',$('#au_q').value.trim())">🔍</button></div>
  ${seg("sort", [["new", "Yangi"], ["bal", "Balans"], ["spent", "Xarid"]])}${seg("flt", [["", "Hammasi"], ["blocked", "🔒 Qulflangan"], ["nophone", "📵 Raqamsiz"]])}
  <div class="lbl">NATIJA: ${A.shown || 0}${(A.shown || 0) >= 300 ? " (eng so'nggi 300 ta)" : ""}</div>${rows || `<p style="color:var(--mut);text-align:center;margin-top:30px">Mijoz topilmadi</p>`}</div>`;}
async function admUser(id) {const r = await api("/api/admin/user?id=" + id);if (!(r && r.ok)) return alert(t("err"));S.aud = r;go("adus");}
function adus() {var _tg$initDataUnsafe3, _tg$initDataUnsafe4;const D_ = S.aud;if (!D_) return "";const u = D_.u,ln = { uz: "O'zbekcha", tg: "Тоҷикӣ", ru: "Русский", en: "English" }[u.lang] || u.lang;
  const kv = (k, v) => `<div style="display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-bottom:1px solid var(--line)"><span style="color:var(--mut)">${k}</span><b style="text-align:right;word-break:break-all">${v}</b></div>`;
  const stl = { done: "✅", pending: "⏳", processing: "⏳", cancelled: "❌", rejected: "❌", expired: "⌛" };
  const lst = (a, f) => a.length ? a.map(f).join("") : `<small style="color:var(--mut)">yo'q</small>`;
  const inv = u.invited_by ? `${esc(u.invited_by.name || "—")} ${u.invited_by.username ? "(@" + esc(u.invited_by.username) + ")" : ""} · ${u.invited_by.id}` : "—";
  return `<div class="adm-wrap">` + admBack("adu", "Mijoz") + `<div class="card" style="text-align:center">${uav({ name: u.name, av: u.av }, 84).replace('class="av"', 'class="av" ').replace("flex:none", "flex:none;margin:0 auto 10px")}<b style="font-size:21px">${esc(u.full || u.name || "—")}</b>${u.blocked ? `<div style="color:#f87171;font-weight:800;margin-top:6px">🔒 QULFLANGAN</div>` : u.frozen ? `<div style="color:#f87171;font-weight:800;margin-top:6px">🧊 MUZLATILGAN · ${esc(u.frozen_until)} gacha</div>` : ""}<div style="color:var(--mut);margin-top:4px">${u.username ? "@" + esc(u.username) : "username yo'q"}</div>${u.bio ? `<div style="color:var(--mut);font-size:14px;margin-top:8px;font-style:italic">${esc(u.bio)}</div>` : ""}
  <div class="flex" style="margin-top:14px;gap:8px">${u.username ? `<button class="btn" style="padding:12px;font-size:14px" onclick="openCh('https://t.me/${esc(u.username)}')">Telegram profili</button>` : ""}<button class="btn" style="padding:12px;font-size:14px;background:#3b3399" onclick="cp(${u.id})">ID nusxalash</button></div></div>
  <div class="card">${kv("ID", u.cid || "—")}${kv("Telegram ID", u.id)}${kv("Telefon", esc(u.phone || "— (bermagan)"))}${kv("Til", ln)}${kv("Ro'yxatdan o'tgan", esc(u.joined || "—"))}${kv("Balans", fmt(u.balance) + " TJS")}${kv("Jami xarid", fmt(u.spent) + " TJS")}${kv("Jami to'ldirgan", fmt(u.topups_total) + " TJS")}${kv("Bajarilgan buyurtmalar", u.oc)}${kv("Taklif qilganlar", u.refs)}${kv("Bonus", fmt(u.bonus) + " TJS")}${kv("Kim taklif qilgan", inv)}</div>
  <div class="lbl">OXIRGI BUYURTMALAR</div><div class="card">${lst(D_.orders, (o) => kv(`${stl[o.status] || ""} #${o.id} ${esc((o.title || "").slice(0, 28))}`, fmt(o.price) + " c.<br><small style='color:var(--mut)'>" + esc(o.ts) + "</small>"))}</div>
  <div class="lbl">OXIRGI TO'LDIRISHLAR</div><div class="card">${lst(D_.topups, (t) => kv(`${stl[t.status] || ""} #${t.id} ${esc(t.method)}`, fmt(t.amount) + " c.<br><small style='color:var(--mut)'>" + esc(t.ts) + "</small>"))}</div>
  ${u.id == (tg && tg.initDataUnsafe && tg.initDataUnsafe.user && tg.initDataUnsafe.user.id) ? "" : `<div class="lbl">SHAXSIY XABAR</div><div class="card"><textarea id="um_t" rows="4" maxlength="3500" placeholder="Mijozga xabar yozing..." style="width:100%;box-sizing:border-box;margin-bottom:10px;resize:vertical"></textarea><button class="btn" id="um_btn" onclick="admMsg(${u.id})">📩 Yuborish</button></div>`}
  ${u.id == (tg === null || tg === void 0 || (_tg$initDataUnsafe3 = tg.initDataUnsafe) === null || _tg$initDataUnsafe3 === void 0 || (_tg$initDataUnsafe3 = _tg$initDataUnsafe3.user) === null || _tg$initDataUnsafe3 === void 0 ? void 0 : _tg$initDataUnsafe3.id) ? "" : admSec(u, D_.log || [])}
  ${u.id == (tg === null || tg === void 0 || (_tg$initDataUnsafe4 = tg.initDataUnsafe) === null || _tg$initDataUnsafe4 === void 0 || (_tg$initDataUnsafe4 = _tg$initDataUnsafe4.user) === null || _tg$initDataUnsafe4 === void 0 ? void 0 : _tg$initDataUnsafe4.id) ? "" : `<button class="btn" id="blk_btn" style="background:${u.blocked ? "#16a34a" : "#dc2626"}" onclick="admBlock(${u.id},${u.blocked ? 0 : 1})">${u.blocked ? "🔓 Qulfdan ochish" : "🔒 Akkauntni qulflash"}</button>`}</div>`;}
function admSec(u, log) {
  const an = { msg: "📩 Xabar yuborildi", freeze: "🧊 Muzlatildi", unfreeze: "🔓 Muzlatish olindi", zero: "💥 Balans 0" },
    lg = log.length ? log.map((g) => `<div style="padding:8px 0;border-bottom:1px solid var(--line)"><b>${an[g.action] || esc(g.action)}</b><br><small style="color:var(--mut)">${esc(g.detail)} · ${esc(g.ts)}</small></div>`).join("") : "";
  return `<div class="lbl">XAVFSIZLIK (faqat admin)</div><div class="card">
  ${u.frozen ? `<div style="color:#f87171;font-weight:700;margin-bottom:10px">🧊 ${esc(u.frozen_until)} gacha muzlatilgan<br><small style="color:var(--mut)">Sabab: ${esc(u.frozen_reason || "—")}</small></div>` : ""}
  <label class="flb" for="fz_r">Sabab${u.frozen ? "" : " (muzlatish uchun majburiy)"}</label><input id="fz_r" maxlength="200" placeholder="Masalan: soxta chek yubordi" style="margin-bottom:12px">
  <button class="btn" style="background:${u.frozen ? "#16a34a" : "#2563eb"};margin-bottom:10px" onclick="admFreeze(${u.id},${u.frozen ? 1 : 0})">${u.frozen ? "🔓 Muzlatishni olish" : "🧊 24 soatga muzlatish"}</button>
  <button class="btn" style="background:#dc2626" onclick="admZero(${u.id},${u.balance})">💥 Balansni 0 qilish (${fmt(u.balance)} c.)</button>
  ${lg ? `<div style="margin-top:14px">${lg}</div>` : ""}</div>`;}
async function admFreeze(id, off) {var _$;const reason = (((_$ = $("#fz_r")) === null || _$ === void 0 ? void 0 : _$.value) || "").trim();
  if (!off && reason.length < 2) return alert("Muzlatish uchun sababni yozing");
  const msg = off ? "Muzlatish olib tashlansinmi?" : "Mijoz 24 soatga muzlatilsinmi? U botdan ham, ilovadan ham foydalana olmaydi, sababni o'z tilida ko'radi.";
  const go2 = async (ok) => {if (!ok) return;const r = await api("/api/admin/freeze", { id, off: !!off, reason, hours: 24 });if (r && r.ok) {toast(off ? "Muzlatish olindi" : "Muzlatildi");await admUser(id);if (S.au) S.au.users.forEach((x) => {if (x.id == id) x.frozen = !off;});} else alert(r && r.msg || t("err"));};
  if (tg && tg.showConfirm) tg.showConfirm(msg, go2);else go2(confirm(msg));}
async function admZero(id, bal) {var _$2;const reason = (((_$2 = $("#fz_r")) === null || _$2 === void 0 ? void 0 : _$2.value) || "").trim(),msg = `Mijoz balansi (${fmt(bal)} c.) 0 qilinsinmi? Bu amalni qaytarib bo'lmaydi (avvalgi summa jurnalga yoziladi).`;
  const go2 = async (ok) => {if (!ok) return;const r = await api("/api/admin/zero", { id, reason });if (r && r.ok) {toast("Balans 0 qilindi");if (S.au) S.au.users.forEach((x) => {if (x.id == id) x.balance = 0;});await admUser(id);} else alert(r && r.msg || t("err"));};
  if (tg && tg.showConfirm) tg.showConfirm(msg, go2);else go2(confirm(msg));}
async function admMsg(id) {const box = $("#um_t"),btn = $("#um_btn"),text = box.value.trim();
  if (!text) return alert("Xabar matnini yozing");
  btn.disabled = true;const r = await api("/api/admin/message", { id, text });btn.disabled = false;
  if (r && r.ok) {box.value = "";toast("Xabar yuborildi ✓");} else alert(r && r.msg || t("err"));}
async function admBlock(id, val) {const msg = val ? "Bu mijoz akkaunti qulflansinmi? U botdan ham, ilovadan ham foydalana olmaydi (o'z tilida «akkauntingiz qulflangan» xabarini oladi)." : "Mijoz qulfdan ochilsinmi?";
  const go2 = async (ok) => {if (!ok) return;const r = await api("/api/admin/block", { id, blocked: !!val });if (r && r.ok) {toast(val ? "Qulflandi 🔒" : "Qulfdan ochildi 🔓");S.aud.u.blocked = !!val;if (S.au) S.au.users.forEach((x) => {if (x.id == id) x.blocked = !!val;});render();} else alert(r && r.msg || t("err"));};
  if (tg && tg.showConfirm) tg.showConfirm(msg, go2);else go2(confirm(msg));}
async function admSaveSet() {const r = await api("/api/admin/save", { game: "", settings: { markup: +$("#a_mk").value, usd_tjs: +$("#a_rt").value } });if (r && r.ok) {toast("Saqlandi");S.cat = (await api("/api/catalog")) || S.cat;admOpen(true);} else alert(r && r.msg || t("err"));}
async function admLoad(id, keep, stay) {const r = await api("/api/admin/game?id=" + encodeURIComponent(id));if (!(r && r.ok && r.game)) return alert(t("err"));
  S.ad = { ...r.game, ed: {}, adds: [], dels: [], rg: {}, newRegs: [], newTabs: [], trn: {}, info: (r.game.info || []).map((x) => ({ img: x.img || "", txt: x.txt || "" })), cur: keep === undefined ? null : keep, hide: r.game.hidden };if (!stay) return go("admg");if (S.view == "admg") {const y = scrollY;render();scrollTo(0, y);}}
async function admVis(i) {const g = S.adm.games[i];if (!g) return;const y = scrollY,nv = !g.hidden;g.hidden = nv;render();scrollTo(0, y);
  const r = await api("/api/admin/save", { game: g.id, hide_game: nv });
  if (r && r.ok) {toast(nv ? "Mijozga ko'rsatilmaydi" : "Mijozga ko'rsatiladi");S.cat = (await api("/api/catalog")) || S.cat;} else
  {g.hidden = !nv;if (S.view == "adm" || S.view == "adgs") {render();scrollTo(0, y);}alert(r && r.msg || t("err"));}}
function admTog(k) {S.ad[k] = !S.ad[k];render();}
function admGame(i) {admLoad(S.adm.games[i].id);}
const admRegs = () => {const a = S.ad,m = new Map();a.regions.forEach((x) => m.set(x.region, { ...x }));a.newRegs.forEach((x) => m.set(x.region, { ...x, fresh: 1 }));Object.entries(a.rg).forEach(([k, v]) => {if (m.has(k)) Object.assign(m.get(k), v);});return [...m.values()];};
const admRows = () => {const a = S.ad;const base = a.items.filter((x) => !a.dels.includes(x.id)).map((x) => ({ ...x, ...(a.ed[x.id] || {}) }));const add = a.adds.map((x, i) => ({ ...x, id: "new" + i, src: "new", auto: null, ov: false }));return [...base, ...add].filter((x) => a.cur === null || x.region == a.cur);};
function admE(id, k, v) {const a = S.ad;if (id.startsWith("new")) {const x = a.adds[+id.slice(3)];if (x) x[k] = k == "price" ? +v : v;return;}const e = a.ed[id] = a.ed[id] || {};e[k] = k == "price" ? +v : v;if (k == "price") delete e.reset;}
function admT(id) {const x = admRows().find((r) => r.id == id);if (!x) return;if (id.startsWith("new")) S.ad.adds[+id.slice(3)].hidden = !x.hidden;else (S.ad.ed[id] = S.ad.ed[id] || {}).hidden = !x.hidden;render();}
function admReset(id) {const e = S.ad.ed[id] = S.ad.ed[id] || {};e.reset = true;e.price = S.ad.items.find((r) => r.id == id).auto;render();}
function admD(id) {if (id.startsWith("new")) S.ad.adds.splice(+id.slice(3), 1);else if (!S.ad.dels.includes(id)) S.ad.dels.push(id);render();}
function admCur(i) {const rs = admRegs();S.ad.cur = i < 0 ? null : rs[i].region;render();}
function admRegAdd() {const v = $("#a_nr").value.trim().slice(0, 20);if (!/^[\w .\-]{1,20}$/.test(v)) return alert("Region nomi: harf yoki raqam, 20 belgigacha");if (admRegs().some((r) => r.region == v)) {S.ad.cur = v;return render();}S.ad.newRegs.push({ region: v, title: "", hidden: false });S.ad.cur = v;render();}
function admRegE(k, v) {const a = S.ad,nr = a.newRegs.find((x) => x.region == a.cur);if (nr) {nr[k] = v;return;}(a.rg[a.cur] = a.rg[a.cur] || {})[k] = v;}
function admRegHide() {const r = admRegs().find((x) => x.region == S.ad.cur);if (!r) return;admRegE("hidden", !r.hidden);render();}
function admAdd() {const n = $("#a_n").value.trim().slice(0, 60),p = +$("#a_p").value;if (!n || !(p >= 0.1)) return alert("Nom va narxni kiriting (narx kamida 0.1)");
  S.ad.adds.push({ name: n, price: p, region: S.ad.cur || "", tab: $("#a_t").value.trim().slice(0, 20) || "📦", sku: $("#a_s").value.trim().slice(0, 60), hidden: false });render();}
const admTabs = () => {const a = S.ad,s = new Set(a.tabs || []);(a.newTabs || []).forEach((x) => s.add(x));return [...s];};
function admTabAdd() {const v = $("#a_nt").value.trim().slice(0, 24);if (!v) return;if (!admTabs().includes(v)) S.ad.newTabs.push(v);render();}
function admTR(i, v) {const a = S.ad,o = admTabs()[i];if (o === undefined) return;const nt = a.newTabs.indexOf(o);if (nt >= 0) a.newTabs[nt] = v.slice(0, 24);else a.trn[o] = v.slice(0, 24);}
const admRenPending = () => Object.entries(S.ad.trn || {}).map(([from, to]) => ({ from, to: String(to).trim() })).filter((x) => x.to && x.to != x.from);
const admDirty = () => {const a = S.ad;return a && (admRenPending().length || Object.keys(a.ed).length || a.adds.length || a.dels.length || Object.keys(a.rg).length || a.newRegs.length || a.hide !== a.hidden);};
function admg() {const a = S.ad;if (!a) return "";const TNT = !!S.u.tenant;const rs = admRegs(),cr = rs.find((x) => x.region == a.cur),rows = admRows(),tabs = admTabs();
  const gsrc = ((S.adm && S.adm.games || []).find((g) => g.id == a.id) || {}).src;
  const chips = rs.length < 2 ? "" : `<div class="card"><div class="lbl" style="margin-top:0">REGION</div><div class="rchips"><a class="${a.cur === null ? "on" : ""}" onclick="admCur(-1)">Hammasi</a>${rs.map((r, i) => `<a class="${a.cur === r.region ? "on" : ""}${r.hidden ? " off" : ""}" onclick="admCur(${i})">${esc(r.title || r.region)}</a>`).join("")}</div></div>`;
  const regCard = cr && !TNT ? `<div class="card"><div class="lbl" style="margin-top:0">REGION: ${esc(cr.region)}</div><input placeholder="Ko'rinadigan nom (ixtiyoriy)" value="${esc(cr.title || "")}" oninput="admRegE('title',this.value)" style="margin-bottom:12px"><div class="flex" style="align-items:center;justify-content:space-between"><b>${cr.hidden ? "Yashirin (mijoz ko'rmaydi)" : "Ko'rinadi"}</b><div class="sw ${cr.hidden ? "off" : ""}" onclick="admRegHide()"></div></div></div>` : "";
  const list = rows.map((x) => {const id = esc(x.id),del = x.src == "cust" || x.src == "new",src = { static: "oddiy", cust: "qo'lda", new: "yangi (saqlanmagan)" }[x.src] || (String(x.sku || "").startsWith("az:") || gsrc == "az" ? "Almaz TJ" : "Donatix");
    const ov = x.auto != null && (x.ov || a.ed[x.id] && a.ed[x.id].price !== undefined && a.ed[x.id].price != x.auto);
    return `<div class="card pc" style="${x.hidden ? "opacity:.5" : ""}"><div class="flex" style="align-items:center;gap:12px;margin-bottom:12px"><input value="${esc(x.name)}" oninput="admE('${id}','name',this.value)" ${x.src == "stars" || TNT ? "disabled" : ""} style="flex:1;font-weight:700">${TNT ? "" : `<div class="sw ${x.hidden ? "off" : ""}" onclick="admT('${id}')" title="Ko'rsatish / yashirish"></div>`}</div>
    <div class="flex" style="gap:12px"><div style="flex:1"><small class="fl">Narx (TJS)</small><input type="number" step="0.01" value="${x.price}" oninput="admE('${id}','price',this.value)"></div>${x.src == "stars" || TNT || tabs.length < 2 ? "" : `<div style="flex:1"><small class="fl">Guruh</small><select onchange="admE('${id}','tab',this.value)">${(tabs.includes(x.tab) ? tabs : [...tabs, x.tab]).map((tn) => `<option value="${esc(tn)}" ${tn == x.tab ? "selected" : ""}>${esc(a.trn && a.trn[tn] || tn)}</option>`).join("")}</select></div>`}</div>
    <div class="meta">${x.region ? `<span class="pill">${esc(x.region)}</span>` : ""}<span class="pill">${src}</span>${x.auto != null ? `<span class="pill">${TNT ? pt("wholesale") : "avto narx"}: ${x.auto}</span>` : ""}${ov ? `<a class="pill lk" onclick="admReset('${id}')">↺ avtoga qaytarish</a>` : ""}${x.sku && !TNT && x.src == "cust" ? `<span class="pill">kod: ${esc(x.sku)}</span>` : ""}${del && !TNT ? `<a class="pill dl" onclick="admD('${id}')">🗑 o'chirish</a>` : ""}</div></div>`;}).join("");
  const cnt = (tn) => a.items.filter((x) => x.tab == tn && !a.dels.includes(x.id)).length;
  const groups = a.stars ? "" : `<div class="card"><div class="lbl" style="margin-top:0">GURUHLAR</div>${tabs.map((tn, i) => {const nw = a.newTabs.includes(tn),v = nw ? tn : a.trn[tn] !== undefined ? a.trn[tn] : tn;return `<div class="flex" style="gap:10px;align-items:center;margin-bottom:10px"><input value="${esc(v)}" placeholder="Nomsiz guruh" oninput="admTR(${i},this.value)" style="flex:1"><span class="pill">${nw ? "yangi" : cnt(tn) + " ta"}</span></div>${nw ? "" : `<small style="color:var(--mut);display:block;margin:-6px 0 10px">${esc(a.items.filter((x) => x.tab == tn).slice(0, 3).map((x) => x.name).join(", "))}</small>`}`;}).join("")}<div class="flex" style="gap:10px;margin-top:4px"><input id="a_nt" placeholder="Yangi guruh nomi" style="flex:1"><button class="btn" style="width:auto;padding:0 22px" onclick="admTabAdd()">＋</button></div><small style="color:var(--mut);display:block;margin-top:10px">Guruh nomini o'zgartiring va pastdagi <b>Saqlash</b> ni bosing. Mahsulotni boshqa guruhga o'tkazish: mahsulot kartasidagi «Guruh» ro'yxatidan tanlang.</small></div>`;
  return `<div class="adm-wrap"><div class="flex" style="align-items:center;gap:14px;margin:6px 0 16px"><div class="av" style="background:var(--card);border:1px solid var(--line);color:var(--tx);width:48px;height:48px;flex:none" onclick="go('adgs')">${I("back", 22)}</div><h1 style="font-size:24px;flex:1">${esc(a.name)}</h1></div>
  ${TNT ? "" : `<div class="card flex" style="align-items:center;justify-content:space-between"><div><b>${a.hide ? "Mijozlarga ko'rinmaydi" : "Mijozlarga ko'rinadi"}</b><br><small style="color:var(--mut)">O'yinni yashirish / ko'rsatish</small></div><div class="sw ${a.hide ? "off" : ""}" onclick="S.ad.hide=!S.ad.hide;render()"></div></div>`}
  ${chips}${regCard}
  <div class="lbl">MAHSULOTLAR (${rows.length})</div>${list || `<p style="color:var(--mut)">Bu yerda mahsulot yo'q.</p>`}
  ${TNT ? "" : a.addOpen ? `<div class="card"><div class="lbl" style="margin-top:0">YANGI MAHSULOT ${a.cur ? "(" + esc(a.cur) + ")" : ""}</div><input id="a_n" placeholder="Nomi (masalan: 100 Diamonds)" style="margin-bottom:12px"><div class="flex" style="margin-bottom:12px;gap:12px"><input id="a_p" type="number" step="0.01" placeholder="Narx (TJS)" style="flex:1">${tabs.length > 1 ? `<input id="a_t" list="a_tl" placeholder="Guruh" style="flex:1"><datalist id="a_tl">${tabs.map((tn) => `<option value="${esc(tn)}">`).join("")}</datalist>` : `<input id="a_t" type="hidden" value="${esc(tabs[0] || "")}">`}</div><input id="a_s" placeholder="Mahsulot kodi (ixtiyoriy, avto yuborish uchun)" style="margin-bottom:12px"><div class="flex" style="gap:10px"><button class="btn" style="background:var(--card2)" onclick="admTog('addOpen')">Yopish</button><button class="btn" onclick="admAdd()">＋ Qo'shish</button></div></div>` : `<button class="btn" style="background:var(--card2);margin-bottom:12px" onclick="admTog('addOpen')">＋ Yangi mahsulot qo'shish</button>`}
  ${TNT ? "" : `<button class="btn" style="background:var(--card2);margin-bottom:12px" onclick="admTog('more')">⚙️ Qo'shimcha sozlamalar ${a.more ? "▲" : "▼"}</button>`}
  ${TNT || !a.more ? "" : groups}
  ${a.infoblocks && !TNT && a.more ? `<div class="card"><div class="lbl" style="margin-top:0">RASM VA TAVSIF</div>${(a.info || []).map((b, i) => `<div style="margin-bottom:14px;padding-bottom:14px;border-bottom:1px solid var(--line)">${b.img ? `<img src="${esc(b.img)}" style="width:100%;border-radius:14px;display:block;margin-bottom:10px">` : ""}<div class="flex" style="gap:8px;margin-bottom:8px"><label class="btn" style="width:auto;flex:1;padding:13px;background:var(--card2);text-align:center;margin:0">🖼 ${b.img ? "Rasmni almashtirish" : "Rasm tanlash"}<input type="file" accept="image/*" style="display:none" onchange="admInfoPick(${i},this)"></label>${b.img ? `<button class="btn" style="width:auto;padding:0 14px;background:var(--card2)" onclick="admInfoRm(${i},1)">✕</button>` : ""}<button class="btn" style="width:auto;padding:0 14px;background:var(--card2);color:#f87171" onclick="admInfoRm(${i})">🗑</button></div><textarea rows="5" placeholder="Tavsif (rasm tagida ko'rinadi)" oninput="S.ad.info[${i}].txt=this.value">${esc(b.txt || "")}</textarea></div>`).join("")}<div class="flex" style="gap:8px"><button class="btn" style="background:var(--card2)" onclick="admInfoAdd()">＋ Blok</button><button class="btn" onclick="admInfoSave()">Saqlash</button></div><small style="color:var(--mut);display:block;margin-top:8px">Blok = rasm + uning tagidagi tavsif. Mijoz bularni o'yin sahifasida ko'radi.</small></div>` : ""}
  ${TNT || !a.more ? "" : `<div class="card"><div class="lbl" style="margin-top:0">YANGI REGION</div><div class="flex" style="gap:10px"><input id="a_nr" placeholder="masalan: CIS, Global, Tojikiston" style="flex:1"><button class="btn" style="width:auto;padding:0 22px" onclick="admRegAdd()">＋</button></div></div>`}
  <div style="padding:0 0 130px">${TNT || !a.more ? "" : `<button class="btn" style="background:var(--card2);color:#f87171" onclick="admDelGame()">🗑 ${a.auto ? "O'yinni o'chirish" : "O'yinni o'chirish (yashirish)"}</button>`}</div>
  <div class="buy"><button class="btn" id="a_save" onclick="admSave()">Saqlash${admDirty() ? " ●" : ""}</button></div></div>`;}
function admInfoAdd() {S.ad.info.push({ img: "", txt: "" });render();}
function admInfoRm(i, onlyImg) {if (onlyImg) S.ad.info[i].img = "";else S.ad.info.splice(i, 1);render();}
function admInfoPick(i, inp) {const f = inp.files && inp.files[0];if (!f) return;const rd = new FileReader();
  rd.onload = () => {const im = new Image();im.onload = () => {const sc = Math.min(1, 900 / Math.max(im.width, im.height)),cv = document.createElement("canvas");cv.width = Math.round(im.width * sc);cv.height = Math.round(im.height * sc);
      cv.getContext("2d").drawImage(im, 0, 0, cv.width, cv.height);S.ad.info[i].img = cv.toDataURL("image/jpeg", .82);render();};im.onerror = () => alert(t("err"));im.src = rd.result;};rd.readAsDataURL(f);}
async function admInfoSave() {const a = S.ad;
  const blocks = (a.info || []).map((b) => ({ txt: b.txt || "", img: (b.img || "").startsWith("data:") ? b.img : b.img ? "keep:" + ((b.img.match(/\/gi\/[^\/]+\/(\d+)/) || [])[1] || "x") : "" }));
  const r = await api("/api/admin/info", { game: a.id, blocks });
  if (r && r.ok) {toast("Saqlandi ✓");S.cat = (await api("/api/catalog")) || S.cat;admLoad(a.id, a.cur, true);} else alert(r && r.msg || t("err"));}
async function admDelGame() {const a = S.ad,msg = a.auto ? "«" + a.name + "» o'yini butunlay o'chirilsinmi?" : "«" + a.name + "» asosiy o'yin, o'chirib bo'lmaydi, lekin mijozlardan yashiriladi. Davom etasizmi?";
  const go2 = async (ok) => {if (!ok) return;const r = await api("/api/admin/save", { game: a.id, del_game: true });
    if (r && r.ok) {toast(r.deleted ? "O'chirildi" : "Yashirildi");S.cat = (await api("/api/catalog")) || S.cat;admOpen(false, "adgs");} else alert(t("err"));};
  if (tg && tg.showConfirm) tg.showConfirm(msg, go2);else go2(confirm(msg));}
async function admSave() {const a = S.ad,b = $("#a_save");if (b) b.disabled = true;
  const ren = admRenPending(),map = {};
  if (ren.length) {const r0 = await api("/api/admin/save", { game: a.id, tabren: ren });
    if (!(r0 && r0.ok)) {if (b) b.disabled = false;return alert(r0 && r0.msg || t("err"));}
    ren.forEach((x) => map[x.from] = x.to);}
  const edits = Object.entries(a.ed).map(([id, e]) => ({ id, ...e, ...(e.tab && map[e.tab] ? { tab: map[e.tab] } : {}) }));
  const adds = a.adds.map((x) => ({ region: x.region, tab: map[x.tab] || x.tab, name: x.name, price: x.price, sku: x.sku, hidden: !!x.hidden }));
  const regions = admRegs().filter((r) => r.fresh || a.rg[r.region]).map((r) => ({ region: r.region, title: r.title || "", hidden: !!r.hidden }));
  const r = await api("/api/admin/save", { game: a.id, edits, adds, dels: a.dels.map((x) => x.slice(1)), regions, hide_game: !!a.hide });
  if (r && r.ok) {toast("Saqlandi ✓");S.cat = (await api("/api/catalog")) || S.cat;admLoad(a.id, a.cur, true);} else {if (b) b.disabled = false;alert(r && r.msg || t("err"));}}
const stamp = (d, day) => {const p = (n) => String(n).padStart(2, "0"),x = `${p(d.getDate())}.${p(d.getMonth() + 1)}.${d.getFullYear()}`;return day ? x : `${x} - ${p(d.getHours())}:${p(d.getMinutes())}`;};
const CHK = {
  tg: { date: "Санаи амалиёт", time: "Вақти амалиёт", no: "Рақами фармоиш", game: "Бозӣ", item: "Маҳсулот", pid: "ID / Username", nick: "Никнейм", sum: "Маблағ", status: "Ҳолат", share: "Фиристодан", copy: "Нусха", again: "Такрор", help: "Дастгирӣ", close: "Пӯшидан" },
  ru: { date: "Дата операции", time: "Время операции", no: "Номер заказа", game: "Игра", item: "Товар", pid: "ID / Username", nick: "Никнейм", sum: "Сумма", status: "Статус", share: "Поделиться", copy: "Копировать", again: "Повторить", help: "Поддержка", close: "Закрыть" },
  uz: { date: "Sana", time: "Vaqt", no: "Buyurtma raqami", game: "O'yin", item: "Mahsulot", pid: "ID / Username", nick: "Nikneym", sum: "Summa", status: "Holat", share: "Ulashish", copy: "Nusxalash", again: "Takrorlash", help: "Yordam", close: "Yopish" },
  en: { date: "Date", time: "Time", no: "Order number", game: "Game", item: "Product", pid: "ID / Username", nick: "Nickname", sum: "Amount", status: "Status", share: "Share", copy: "Copy", again: "Repeat", help: "Support", close: "Close" } };
const CHK_SUB = { tg: "Тез • Боэътимод • 24/7", ru: "Быстро • Надёжно • 24/7", uz: "Tez • Ishonchli • 24/7", en: "Fast • Reliable • 24/7" };
// Dumaloq muhr: rangi holatga qarab (currentColor)
const chkSeal = (word, cls) => `<svg class="chk-seal chk-${cls}" viewBox="0 0 200 200" role="img" aria-label="${esc(word)}">
<defs><path id="sl-top" d="M28 100a72 72 0 0 1 144 0"/><path id="sl-bot" d="M18 100a82 82 0 0 0 164 0"/></defs>
<g fill="none" stroke="currentColor"><circle cx="100" cy="100" r="95" stroke-width="5"/><circle cx="100" cy="100" r="88" stroke-width="1.5"/><circle cx="100" cy="100" r="62" stroke-width="2"/></g>
<g fill="currentColor" font-weight="800" text-anchor="middle">
<text font-size="17" letter-spacing="3"><textPath href="#sl-top" startOffset="50%">DIAVEX SHOP</textPath></text>
<text font-size="13" letter-spacing="3"><textPath href="#sl-bot" startOffset="50%">★ OFFICIAL ★</textPath></text>
<circle cx="23" cy="100" r="3"/><circle cx="177" cy="100" r="3"/>
<text x="100" y="78" font-size="20">★ ★ ★</text><text x="100" y="142" font-size="20">★ ★ ★</text></g>
<rect x="14" y="85" width="172" height="32" rx="5" fill="#fff" stroke="currentColor" stroke-width="3"/>
<text x="100" y="108" fill="currentColor" font-size="21" font-weight="900" text-anchor="middle"${word.length > 8 ? ' textLength="156" lengthAdjust="spacingAndGlyphs"' : ""}>${esc(word)}</text></svg>`;
const chkRows = (x) => {const L = CHK[LANG] || CHK.tg,d = String(x.date);
  return [[L.game, x.game], [L.item, x.item || x.title], [L.sum, fmt(x.price) + " TJS"], [L.nick, x.nick], [L.pid, x.pid], [L.no, "#" + x.id], [L.date, d.slice(0, 10)], [L.time, d.slice(11)], [L.status, t(ST[x.status] || "st_wait")]].filter((r) => r[1]);};
const chkText = (x) => "DIAVEX SHOP\n" + chkRows(x).map(([k, v]) => `${k}: ${v}`).join("\n");
const chkFind = (id) => (S.hist.orders || []).find((o) => o.id == id);
const chkGame = (x) => S.cat.games.find((g) => g.name == x.game);
function closeCheck() {const o = document.getElementById("chk");if (o) o.remove();}
function openCheck(id) {const x = chkFind(id);if (!x) return;closeCheck();const L = CHK[LANG] || CHK.tg,rows = chkRows(x);
  const cls = x.status == "done" ? "ok" : x.status == "cancelled" ? "no" : "wait";
  const act = (ic, label, fn) => `<a onclick="${fn}"><i>${I(ic, 24)}</i><span>${label}</span></a>`;
  const o = document.createElement("div");o.id = "chk";o.onclick = (e) => {if (e.target == o) closeCheck();};
  o.innerHTML = `<div class="chk-sheet"><div class="chk-grip"></div>
  <div class="chk-head"><img src="/logo.png" alt="" onerror="this.remove()"><div><b>DIAVEX SHOP</b><small>${CHK_SUB[LANG] || CHK_SUB.tg}</small></div></div>
  <div class="chk-list">${rows.map(([k, v], n) => `<div><span>${k}:</span><b${n == rows.length - 1 ? ` class="chk-${cls}"` : ""}>${esc(v)}</b></div>`).join("")}</div>
  ${chkSeal(t(ST[x.status] || "st_wait").toUpperCase(), cls)}
  <div class="chk-acts">${act("send", L.share, `shareCheck(${+x.id})`)}${act("copy", L.copy, `copyCheck(${+x.id})`)}${chkGame(x) ? act("refresh", L.again, `againCheck(${+x.id})`) : ""}${act("headset", L.help, "closeCheck();go('sup')")}</div>
  <button class="chk-close" onclick="closeCheck()">${L.close}</button></div>`;
  document.body.appendChild(o);}
function shareCheck(id) {const x = chkFind(id);if (!x) return;
  const url = `https://t.me/share/url?url=${encodeURIComponent("https://t.me/" + S.cat.bot)}&text=${encodeURIComponent(chkText(x))}`;
  if (tg && tg.openTelegramLink) tg.openTelegramLink(url);else window.open(url, "_blank");}
function copyCheck(id) {const x = chkFind(id);if (!x || !navigator.clipboard) return;navigator.clipboard.writeText(chkText(x));toast(t("copied"));}
function againCheck(id) {const x = chkFind(id),g = x && chkGame(x);if (!g) return;closeCheck();openGame(g.id);}
function hist() {const H = S.hist,tab = S.htab == "fin" ? "fin" : "orders",f = (tab == "fin" ? S.ff : S.hf) || "all";
  const head = `<div class="htabs">${[["orders", "orders"], ["fin", "balance"]].map(([k, n]) => `<a class="${tab == k ? "on" : ""}" onclick="setH('htab','${k}')">${t(n)}</a>`).join("")}</div>
  <div class="hupd" onclick="refreshHist()">${t("updated")}: ${S.histAt ? stamp(S.histAt) : ""} ${I("refresh", 16)}</div>`;
  const chips = (arr, key) => `<div class="reg chips" style="margin:0 0 14px">${arr.map(([k, n]) => `<a class="${f == k ? "on" : ""}" onclick="setH('${key}','${k}')">${t(n)}</a>`).join("")}</div>`;
  // sana bo'yicha guruhlash: har bir kun — bitta oq karta
  const days = (list, row) => {const g = new Map();list.forEach((x) => {const d = String(x.date).slice(0, 10);if (!g.has(d)) g.set(d, []);g.get(d).push(row(x, String(x.date).slice(11)));});
    const today = stamp(new Date(), true);return [...g].map(([d, r]) => `<div class="hday">${d == today ? t("today") : esc(d)}</div><div class="hbox">${r.join("")}</div>`).join("") || `<p class="hem">—</p>`;};
  const line = (top, main, sub, right, mark, time, oid) => `<div class="hline"${oid ? ` onclick="openCheck(${+oid})"` : ""}><small>${top}</small><div><b class="hm">${main}</b><b class="hv">${right}${mark}</b></div><div><span>${sub}</span><span>${time}</span></div></div>`;
  const mark = (k, p) => `<i class="hk ${k}">${hi(p, 14)}</i>`,OK = mark("ok", '<path d="M5 12.500l4.500 4.500L19 7.500"/>'),NO = mark("no", '<path d="M7 7l10 10M17 7L7 17"/>'),WAIT = mark("wait", '<path d="M12 7v5l3 2"/>');
  if (tab == "orders") {const list = (H.orders || []).filter((x) => f == "all" || x.status == f || f == "pending" && x.status == "processing");
    return head + chips([["all", "st_all"], ["done", "st_done"], ["pending", "st_wait"], ["cancelled", "st_cancel"]], "hf") + days(list, (x, time) => line(`${esc(x.game || "")} · #${x.id}`, esc(x.item || x.title), `<em class="st-${x.status}">${t(ST[x.status] || "st_wait")}</em>`, `${fmt(x.price)} TJS`, x.status == "done" ? OK : x.status == "cancelled" ? NO : WAIT, time, x.id));}
  const fin = H.fin || [],inc = fin.filter((x) => x.amount > 0).reduce((a, x) => a + x.amount, 0),exp = fin.filter((x) => x.amount < 0).reduce((a, x) => a - x.amount, 0);
  const sum = (lb, val, sg, c) => `<div class="card" style="margin:0"><small style="color:var(--mut)">${t(lb)}</small><div style="font-size:22px;font-weight:800;color:var(--${c});margin-top:4px">${sg}${fmt(val)} TJS</div></div>`;
  const name = (x) => x.title == "Top up" ? t("fin_topup") : x.title == "Referral bonus" ? t("fin_ref") : x.title == "Refund" ? t("fin_refund") : x.title.startsWith("Promo ") ? t("promo_title") + " " + x.title.slice(6) : x.title;
  return head + `<div class="flex" style="margin-bottom:14px"><div style="flex:1">${sum("total_income", inc, "+", "ok")}</div><div style="flex:1">${sum("total_expense", exp, "−", "bad")}</div></div>` + chips([["all", "st_all"], ["in", "income"], ["out", "expense"]], "ff") + days(fin.filter((x) => f == "all" || (f == "in" ? x.amount > 0 : x.amount < 0)), (x, time) => {const p = x.amount > 0;return line(t("balance"), esc(name(x)), t(p ? "income" : "expense"), `<span class="${p ? "ok" : ""}">${p ? "+" : "−"}${fmt(Math.abs(x.amount))} TJS</span>`, OK, time);});}
function friends() {const l = `https://t.me/${S.cat.bot}?start=${S.u.ref}`,c = (a, b) => `<div class="card" style="text-align:center;margin:0"><h2>${a}</h2><small>${b}</small></div>`,tl = (ic, bg, col, k, fn) => `<div class="card" style="margin:0;text-align:center" onclick="${fn}"><div class="ti" style="background:${bg};color:${col};margin:0 auto 8px">${I(ic, 22)}</div><b style="font-size:14px">${t(k)}</b></div>`;
  return `<div class="hero"><small>+ ${t("bonus")}</small><h1>${t("invite")}</h1><p>${t("invsub")}</p></div>
  <div class="row3" style="margin-bottom:14px">${c(S.u.refs, t("invited"))}${c(S.u.buyers || 0, t("buyers"))}${c(fmt(S.u.bonus), t("bonus"))}</div>
  ${rewardCard()}<div class="row3" style="grid-template-columns:1fr 1fr;margin-bottom:14px">${tl("trophy", "#33290f", "#facc15", "top_donors", "openTop('donors')")}${tl("wallet", "#12302a", "#22c993", "top_topups", "openTop('topups')")}</div>
  <div class="card"><div class="lbl">${t("mylink")}</div><div class="card" style="background:var(--bg);color:var(--mut);word-break:break-all;padding:14px">${l}</div><div class="flex"><button class="btn" onclick="tg&&tg.openTelegramLink('https://t.me/share/url?url='+encodeURIComponent('${l}'))">${t("send")}</button><button class="btn sec" style="background:var(--card2)" onclick="navigator.clipboard.writeText('${l}')">${t("copy")}</button></div></div>
  <div class="card"><b>${t("rule")}</b> <span style="float:right;background:var(--ok);color:#fff;padding:4px 12px;border-radius:20px">2%</span></div>`;}

const note = () => go("ntf");
const NTF = {
  uz: { top_ok: "Balans to'ldirildi", top_no: "To'lov rad etildi", ord_ok: "Buyurtma bajarildi", ord_no: "Buyurtma bekor qilindi", ord_wait: "Buyurtma bekor qilindi", sup: "Yordamdan javob keldi", back: "balansga qaytarildi", empty: "Hozircha bildirishnoma yo'q" },
  tg: { top_ok: "Баланс пур шуд", top_no: "Пардохт рад шуд", ord_ok: "Фармоиш иҷро шуд", ord_no: "Фармоиш бекор шуд", ord_wait: "Фармоиш бекор шуд", sup: "Ҷавоб аз дастгирӣ", back: "ба баланс баргашт", empty: "Ҳоло огоҳинома нест" },
  ru: { top_ok: "Баланс пополнен", top_no: "Платёж отклонён", ord_ok: "Заказ выполнен", ord_no: "Заказ отменён", ord_wait: "Заказ отменён", sup: "Ответ поддержки", back: "возвращено на баланс", empty: "Уведомлений пока нет" },
  en: { top_ok: "Balance topped up", top_no: "Payment declined", ord_ok: "Order completed", ord_no: "Order cancelled", ord_wait: "Order cancelled", sup: "Support replied", back: "returned to balance", empty: "No notifications yet" } };
const NTI = { top_ok: ["wallet", "ok"], top_no: ["ban", "bad"], ord_ok: ["check", "ok"], ord_no: ["ban", "bad"], ord_wait: ["clock", "bad"], sup: ["chat", "inf"] };
function ntText(x) {const L = NTF[LANG] || NTF.uz,sum = fmt(x.amount) + " " + t("cur");
  return x.kind == "sup" ? x.title : x.kind == "top_ok" ? "+" + sum : x.kind == "top_no" ? "#" + x.ref : x.kind == "ord_ok" ? x.title + " · #" + x.ref : "#" + x.ref + " · " + sum + " " + L.back;}
function ntfv() {const L = NTF[LANG] || NTF.uz,list = (S.nt || {}).items || [],p = (n) => String(n).padStart(2, "0");
  const rows = list.map((x) => {const [ic, cl] = NTI[x.kind] || ["bell", "inf"],d = new Date(x.ts * 1000),txt = ntText(x);
    return `<a class="nt${x.seen ? "" : " new"}" onclick="ntOpen('${x.kind}',${+x.ref})"><span class="nt-ic ${cl}">${I(ic, 20)}</span><div><b>${esc(L[x.kind] || x.kind)}</b><p>${esc(txt)}</p><small>${p(d.getDate())}.${p(d.getMonth() + 1)} · ${p(d.getHours())}:${p(d.getMinutes())}</small></div></a>`;}).join("");
  return `<div class="cx">${cxHead("go('menu')", t("notif"), "")}${rows ? `<div class="nts">${rows}</div>` : `<p class="hem">${L.empty}</p>`}</div>`;}
function ntOpen(kind, ref) {
  if (kind == "sup") return go("sup").then(() => openTk(ref));
  S.htab = kind.startsWith("top") ? "fin" : "orders";go("hist");}
// Sahifa ochilganda ro'yxatdagilar o'qilgan bo'ladi (belgi serverda ham o'chadi)
async function ntSeen() {const it = (S.nt || {}).items || [];if (!it.length || S.view != "ntf") return;
  if (it.some((x) => !x.seen) || S.u.notif_unread) {await api("/api/notes/seen", { last: it[0].id });S.u.notif_unread = 0;}}
const sec = () => modal(t("security"), t("security_body"), t("gotit"));
const PFL = { tg: ["Ҳисоб", "Танзимот", "Дастгирӣ"], ru: ["Аккаунт", "Настройки", "Поддержка"], uz: ["Hisob", "Sozlamalar", "Yordam"], en: ["Account", "Preferences", "Support"] };
const LNG = [["uz", "O'zbek"], ["tg", "Тоҷикӣ"], ["ru", "Русский"], ["en", "English"]];
const toggleTheme = () => {document.body.classList.toggle("light");localStorage.setItem("light", document.body.classList.contains("light") ? 1 : "");render();};
function set() {var _tg$initDataUnsafe5;const u = S.u,tu = (tg === null || tg === void 0 || (_tg$initDataUnsafe5 = tg.initDataUnsafe) === null || _tg$initDataUnsafe5 === void 0 ? void 0 : _tg$initDataUnsafe5.user) || { first_name: S.u.name || "" },nm = esc(((tu.first_name || "") + " " + (tu.last_name || "")).trim() || "—"),light = document.body.classList.contains("light");
  const av = tu.photo_url ? `<img src="${esc(tu.photo_url)}" alt="">` : ini(tu.first_name);
  const row = (ic, label, fn, val, right) => `<div class="pf-row" onclick="${fn}">${I(ic, 20)}<b>${label}</b>${val ? `<small>${val}</small>` : ""}${right || '<span class="pf-ar">→</span>'}</div>`;
  const group = (title, rows) => `<div class="pf-lbl">${title}</div><div class="pf-box">${rows}</div>`;
  const L = PFL[LANG] || PFL.tg,lang = (LNG.find((x) => x[0] == LANG) || ["", ""])[1];
  const langs = S.langOpen ? `<div class="pf-langs">${LNG.map(([k, n]) => `<a class="${LANG == k ? "on" : ""}" onclick="S.langOpen=false;chLang('${k}')">${n}</a>`).join("")}</div>` : "";
  const account = row("uplus", t("invite"), "go('friends')") + row("bell", t("notif"), "note()") + row("shield", t("security"), "sec()") +
    (u.admin ? row("tools", "Admin panel", "admOpen()") : "") + (!window.TN || window.TN == "0" ? row("users", pt("title"), "plOpen()") : "");
  const prefs = row("globe", t("lang"), "S.langOpen=!S.langOpen;render()", lang) + langs +
    row("moon", t("night"), "toggleTheme()", "", `<div class="sw ${light ? "off" : ""}"></div>`) + row("gift", t("promo_title"), "openPromo()");
  const help = row("chat", t("support"), "go('sup')") + row("star", t("reviews"), "openReviews()");
  const money = (lb, val) => `<div><small>${t(lb)}</small><b>${fmt(val)} <i>${t("cur")}</i></b></div>`;
  return `<div class="pf"><h1>${t("profile")}</h1>
  <div class="pf-box pf-me"><div class="pf-user"><div class="pf-av">${av}</div><div class="pf-name"><b>${nm}</b><small>${tu.username ? "@" + esc(tu.username) : ""}</small><span onclick="cp(${tu.id || 0})">ID: ${tu.id || ""} ${I("copy", 13)}</span></div></div>
  <div class="pf-money">${money("balance", u.balance)}${money("spent", u.spent)}</div><button class="btn" onclick="go('topup')">${t("topup")}</button></div>
  ${group(L[0], account)}${group(L[1], prefs)}${group(L[2], help)}
  ${u.web ? `<div class="pf-box pf-out">${row("back", window.authT ? authT("logout") : "Log out", "webLogout()")}</div>` : ""}</div>`;}
const TOPC = {};
function openTop(k) {S.tk = k;S.tp = "week";loadTop();}
async function loadTop() {const key = S.tk + S.tp;S.top = TOPC[key] || [];S.topWait = !TOPC[key];go("top");
  const r = await api(`/api/top?kind=${S.tk}&period=${S.tp}`);if (S.tk + S.tp != key) return;S.topWait = false;if (r && r.items) S.top = TOPC[key] = r.items;redraw("top");}
function topv() {const T = S.top || [],tp = S.tp || "week";
  const rows = T.map((x, i) => {const m = ["🥇", "🥈", "🥉"][i];return `<div class="rk ${i < 3 ? "gold" : ""}"><span style="width:34px;text-align:center;font-size:${m ? 22 : 16}px;color:var(--mut);font-weight:700">${m || i + 1}</span><div class="av" style="position:relative;width:52px;height:52px;background:hsl(${((x.name || "?").charCodeAt(0) || 0) * 37 % 360} 55% 42%)">${ini(x.name)}${avi(x.av)}</div><b class="tr" style="flex:1">${esc(x.name)}</b><b style="flex:none">${fmt(x.total)} TJS</b></div>`;}).join("");
  return `<div class="flex" style="align-items:center;gap:14px;margin:8px 0 18px"><div class="av" style="background:var(--card);border:1px solid var(--line);color:var(--tx);width:48px;height:48px" onclick="go('friends')">${I("back", 22)}</div><h1>${t(S.tk == "donors" ? "top_donors" : "top_topups")}</h1></div>
  <div class="seg" style="margin:0 0 16px">${[["week", "week"], ["month", "month"], ["all", "alltime"]].map(([k, n]) => `<a class="${tp == k ? "on" : ""}" onclick="S.tp='${k}';loadTop()">${t(n)}</a>`).join("")}</div>${rows || (S.topWait ? skel("top", 7) : `<p style="color:var(--mut);text-align:center;margin-top:40px">${t("no_data")}</p>`)}`;}
async function chLang(l) {await setLang(l);api("/api/lang", { lang: l });render();}
// ---------- Tortib yangilash (pull to refresh): pastga torting -> skeleton -> yangi ma'lumot ----------
const PTR_MIN = 80, PTR_SKIP = ["admg", "mkn", "adb", "res", "pay"];   // yozilayotgan forma / natija sahifasi: yangilanmaydi
let ptrBusy = false;
async function ptrLoad(v) {
  const [me, cat] = await Promise.all([api("/api/me"), api("/api/catalog")]);
  if (S.locked) return true;
  const ok = !!(me && !me.error);
  if (ok) {Object.assign(S.u, me);S.balAt = new Date();}
  if (cat && cat.games) {S.cat = cat;if (S.game) S.game = cat.games.find((g) => g.id == S.game.id) || S.game;}
  if (URLS[v]) return (await pull(v)) !== false && ok || !!HAVE[v] && ok;
  if (v == "tk" && S.tk && S.tk.id) {const r = await api((S.u.admin ? "/api/admin/ticket?id=" : "/api/ticket?id=") + S.tk.id);if (!r || r.error) return false;S.tk = r;}
  if (v == "top") {const key = S.tk + S.tp,r = await api(`/api/top?kind=${S.tk}&period=${S.tp}`);if (!(r && r.items)) return false;TOPC[key] = r.items;if (S.tk + S.tp == key) S.top = r.items;}
  if (v == "game" && S.game) await loadSaved();
  if (v == "menu" || v == "mkd") await mkLoad();
  if (v == "mkm") {const r = await api("/api/mk/mine");if (r && r.ok) S.mkm = r;}
  if (v == "abots") await abLoad();
  if (v == "adm" || v == "adgs") await admOpen(true);
  if (v == "ads") await admStats();
  if (v == "ada") await admAlerts();
  if (v == "adt") await adtLoad();
  if (v == "adu") await admUsers();
  if (v == "adus" && S.aud) {const r = await api("/api/admin/user?id=" + S.aud.u.id);if (r && r.ok) S.aud = r;}
  if (v == "adp" && S.adp) await admPromoReload();
  if (v == "plat") {const r = await api("/api/platform/mine");if (r && r.ok) S.pl = { ...r, load: true };}
  return ok;}
async function ptrRefresh() {
  if (ptrBusy || S.locked) return;ptrBusy = true;const v = S.view;
  if (v != "tk") $("#app").innerHTML = skel(v == "menu" ? "home" : v == "games" ? "grid" : v == "hist" || v == "rev" ? v : "cards", 5);
  let ok = false;
  try {[ok] = await Promise.all([ptrLoad(v), new Promise((z) => setTimeout(z, 600))]);} catch (e) {}
  ptrBusy = false;if (S.locked) return;
  if (S.view == v) {render();if (v == "tk") tkScroll();}
  ptrIcon(0);if (!ok) toast(t("err"));}
function ptrIcon(d, spin) {
  let e = document.getElementById("ptr");
  if (d <= 0 && !spin) {if (e) e.remove();return;}
  if (!e) {e = document.createElement("div");e.id = "ptr";e.innerHTML = I("refresh", 20);document.body.appendChild(e);}
  const p = Math.min(d / PTR_MIN, 1);e.className = p >= 1 ? "on" : "";
  e.style.opacity = p;e.style.transform = `translate(-50%,${Math.round(p * 46)}px) rotate(${Math.round(p * 270)}deg)`;}
(function () {
  let y0 = null, x0 = 0, d = 0, scrolledAt = 0;
  const top = () => Math.max(scrollY, document.documentElement.scrollTop, document.body.scrollTop) <= 0;
  addEventListener("scroll", () => {scrolledAt = Date.now();}, { passive: true, capture: true });
  const can = (el) => {
    if (ptrBusy || S.locked || PTR_SKIP.includes(S.view) || !top() || Date.now() - scrolledAt < 400 || !el.closest || !(el == document.body || el == document.documentElement || el.closest("#app")) || el.closest("input,textarea,select") || document.querySelector("#chk,#hsh")) return false;
    for (let n = el; n; n = n.parentElement) if (n.scrollTop > 0) return false;
    return true;};
  document.addEventListener("touchstart", (e) => {d = 0;y0 = e.touches.length == 1 && e.touches[0].clientY < innerHeight * .4 && can(e.target) ? e.touches[0].clientY : null;if (y0 !== null) x0 = e.touches[0].clientX;}, { passive: true });
  document.addEventListener("touchmove", (e) => {
    if (y0 === null) return;
    const dy = e.touches[0].clientY - y0, dx = Math.abs(e.touches[0].clientX - x0);
    if (!top() || dy <= 0 || !d && dx > dy) {y0 = null;d = 0;ptrIcon(0);return;}
    d = dy * .55;ptrIcon(d);}, { passive: true });
  const end = (e) => {if (y0 === null) return;y0 = null;if (e.type == "touchend" && d >= PTR_MIN) ptrRefresh();else ptrIcon(0);d = 0;};
  document.addEventListener("touchend", end);document.addEventListener("touchcancel", end);
})();
try {tg && tg.disableVerticalSwipes && tg.disableVerticalSwipes();} catch (e) {}   // aks holda Telegram pastga tortishda ilovani yopadi
init();
setInterval(async () => {if (S.view != "friends" || !S.u || document.hidden) return;const o = (S.u.refs || 0) + "/" + ((S.u.reward || {}).prog || 0);await refreshMe();if (S.view == "friends" && o != (S.u.refs || 0) + "/" + ((S.u.reward || {}).prog || 0)) render();}, 15000);
const TKS = { wait: "tk_wait", new: "tk_newr", closed: "tk_closed", open: "tk_open" };
const sbd = (n) => n > 0 ? `<b class="sbd">${n > 99 ? "99+" : n}</b>` : "";
const DLOGO = (w) => `<img src="/Diavex-D-logo.png?v=3" alt="D" style="width:${w}px;height:${w}px;object-fit:cover;border-radius:50%">`;
const SUPAV = (w) => `<i class="cxav cxd" style="width:${w}px;height:${w}px">${DLOGO(w)}</i>`;
const cxHead = (back, sub, right) => `<div class="cxh"><button class="cxback" onclick="${back}" aria-label="back">${I("back", 22)}</button>${SUPAV(46, "sa")}<div class="cxt"><b>DIAVEX SHOP</b><small>${sub}</small></div>${right || ""}</div>`;
const supWelcome = () => `<div class="cxw"><div class="cxbig cxd">${DLOGO(104)}</div><b>DIAVEX SHOP</b><small>${t("sup_sub")}</small></div><div class="tkm ot"><div class="tkw">DIAVEX SHOP</div><div class="tkt">${t("sup_hello")}</div></div>`;
function supv() {const A = !!S.u.admin,L = S.sup.items || [];
  const right = `<button class="cxr" onclick="go('sup')" aria-label="refresh">${I("refresh", 22)}</button>`;
  const sub = A ? t("support") + (S.sup.unread ? " · " + S.sup.unread : "") : t("sup_online");
  const nw = A ? "" : `<button class="cxnew" onclick="tkNew()"><i>＋</i><span>${t("tk_new").replace(/^[＋+]\s*/, "")}</span></button>`;
  const rows = L.map((x) => `<div class="tkc" onclick="openTk(${x.id})"><div style="flex:1;min-width:0"><div class="sm">${fdt(x.ts)}${A ? " · " + esc(x.name) : ""}</div><b class="tr">${esc(x.last || "—")}</b><div class="sm2">#${x.id}</div></div><div style="text-align:right;flex:none"><span class="tb ${x.status}">${t(TKS[x.status])}</span>${x.unread > 0 ? `<div>${sbd(x.unread).replace('class="sbd"', 'class="sbd st"')}</div>` : ""}</div></div>`).join("");
  return `<div class="cx">${cxHead("go('menu')", sub, right)}${nw}${rows ? `<div class="cxl">${rows}</div>` : A ? `<p class="hem">${t("tk_none")}</p>` : supWelcome()}</div>`;}
const tkMsgs = () => {const T = S.tk,A = !!S.u.admin;return (T.msgs || []).map((m) => {const me = A ? m.f == "a" : m.f == "u",who = me ? t("tk_you") : A ? "👤 " + esc(T.name || "—") : "DIAVEX SHOP";return `<div class="tkm ${me ? "me" : "ot"}"><div class="tkw">${who}</div><div class="tkt">${m.v ? `<button class="vplay" onclick="vPlay(this,${+m.v})">▶ ${esc(m.t)}</button>` : esc(m.t).replace(/\n/g, "<br>")}</div><div class="tkd">${fdt(m.ts)}</div></div>`;}).join("");};
function tkGrow(e) {const c = e.closest(".cxc");if (c) c.classList.toggle("typed", !!e.value.trim());e.style.height = "auto";e.style.height = Math.min(e.scrollHeight, 112) + "px";}
function tkChip(k) {const x = $("#tkx");if (x) {x.value = t(k);x.focus();tkGrow(x);}}
function tkv() {const T = S.tk,A = !!S.u.admin,nw = !T.id;
  const sub = nw ? t("sup_online") : "#" + T.id + " · " + t(TKS[T.status]);
  const adm = A && !nw ? `<div class="cxadm">👤 ${esc(T.name || "—")}${T.username ? " · @" + esc(T.username) : ""} · <code>${T.uid}</code></div>` : "";
  const chips = !A && nw ? `<div class="cxchips"><a onclick="tkChip('sup_q1')">${t("sup_q1")}</a><a onclick="tkChip('sup_q2')">${t("sup_q2")}</a></div>` : "";
  return `<div class="cx cxchat">${cxHead("go('sup')", sub, A && !nw && !T.closed ? `<button class="cxr" onclick="tkClose()" aria-label="${t("tk_close")}">✅</button>` : "")}${adm}<div id="tkm" class="cxm">${nw ? supWelcome() : tkMsgs()}</div>
  <div class="cxf">${chips}<div id="emo" class="emo" hidden>${EMOJI.map((x) => `<a onclick="emoAdd('${x}')">${x}</a>`).join("")}</div><div class="cxc"><div class="pill"><button class="emb" onclick="$('#emo').hidden=!$('#emo').hidden" aria-label="emoji">${hi('<circle cx="12" cy="12" r="9.5"/><path d="M8 14.5s1.5 2 4 2 4-2 4-2"/><path d="M9 9h.01M15 9h.01"/>', 26)}</button><textarea id="tkx" rows="1" oninput="tkGrow(this)" onfocus="$('#emo').hidden=true" placeholder="${esc(T.closed ? t("tk_ph_closed") : t("tk_ph"))}"></textarea><div class="recbar"><i></i><b id="vtime">0:00</b><span>${esc((VT[LANG] || VT.ru)[2])}</span></div></div><button class="cxs" id="mic" onpointerdown="vDown(event)" onpointermove="vMove(event)" onpointerup="vUp()" onpointercancel="vStop(false)" oncontextmenu="return false" aria-label="voice">${hi('<rect x="9" y="2.5" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3.5"/>', 26)}</button><button class="cxs" id="tks" onclick="tkSend()" aria-label="${t("tk_send")}">${hi('<path d="M22 2 11 13"/><path d="M22 2 15 22l-4-9-9-4 20-7z"/>', 22)}</button></div></div></div>`;}
function tkScroll() {const e = $("#tkm");if (e) e.scrollTop = e.scrollHeight;}
async function openTk(id) {const r = await api((S.u.admin ? "/api/admin/ticket?id=" : "/api/ticket?id=") + id);if (!r || r.error) return alert(t("tk_err"));S.tk = r;S.view = "tk";S._me = 0;render();scrollTo(0, 0);tkScroll();}
function tkNew() {S.tk = { id: 0, msgs: [], status: "wait" };S.view = "tk";render();scrollTo(0, 0);}
async function tkSend() {if (S.tkb) return;const x = $("#tkx"),txt = (x && x.value || "").trim();if (!txt) return;S.tkb = 1;const b = $("#tks");if (b) b.disabled = true;
  try {const A = !!S.u.admin,r = A ? await api("/api/admin/ticket/reply", { id: S.tk.id, text: txt }) : !S.tk.id ? await api("/api/ticket/new", { text: txt }) : await api("/api/ticket/send", { id: S.tk.id, text: txt });
    if (!r || r.error) {alert(t(r && r.error == "limit" ? "tk_limit" : r && r.error == "rate" ? "tk_rate" : "tk_err"));return;}
    await openTk(r.id || S.tk.id);} finally {S.tkb = 0;const b2 = $("#tks");if (b2) b2.disabled = false;}}
// ---------- OVOZLI XABAR ----------
const VT = { uz: ["Mikrofonga ruxsat berilmadi", "Bu qurilmada ovoz yozib bo'lmaydi", "‹ Bekor qilish uchun suring"], tg: ["Ба микрофон иҷозат дода нашуд", "Дар ин дастгоҳ овоз сабт намешавад", "‹ Барои бекор кардан кашед"], ru: ["Нет доступа к микрофону", "Это устройство не поддерживает запись", "‹ Влево — отмена"], en: ["Microphone access denied", "Recording is not supported on this device", "‹ Slide to cancel"] };
const VMAX = 120, VURL = {};
const EMOJI = ["😀", "😂", "😊", "😍", "😎", "🤔", "😢", "😡", "👍", "👎", "🙏", "👌", "👏", "🔥", "❤️", "💯", "✅", "❌", "🎮", "💰", "💳", "🎁", "👋", "🤝"];
function emoAdd(x) {const e = $("#tkx");if (e) {e.value += x;tkGrow(e);}}
let VX = 0;
function vDown(e) {if (e.button > 0 || VR || S.tkb) return;e.preventDefault();VX = e.clientX;try {e.target.closest("button").setPointerCapture(e.pointerId);} catch (_) {}vStart();}
function vMove(e) {if (VR && VX - e.clientX > 90) vStop(false);}
function vUp() {if (VR) vStop(!!VR.mr && Date.now() - VR.t0 > 700);}
let VR = null;
// Mikrofon bir marta so'raladi: oqim chatdan chiqquncha saqlanadi
let VS = null, VSP = null;
function vMic() {
  if (VS && VS.getAudioTracks().some((x) => x.readyState == "live")) return Promise.resolve(VS);
  return VSP || (VSP = navigator.mediaDevices.getUserMedia({ audio: true }).then((s) => (VS = s)).finally(() => {VSP = null;}));
}
const vIdle = () => {if (VS && !VR) VS.getTracks().forEach((x) => {x.enabled = false;});};
function vRelease() {if (VR) vStop(false);if (VS) VS.getTracks().forEach((x) => x.stop());VS = null;}
document.addEventListener("visibilitychange", () => {if (document.hidden) vRelease();});
setInterval(() => {if (VS && S.view != "tk") vRelease();}, 1000);
const vHead = () => ({ "X-Init": (tg && tg.initData) || "", "X-Web": "1", "X-Tenant": window.TN || "0" });
function vUI(on, label) {const m = $("#mic"), c = $(".cxc"), e = $("#vtime");if (m) m.classList.toggle("rec", on);if (c) c.classList.toggle("rec", on);if (e) e.textContent = label || "0:00";}
async function vStart() {
  if (VR || S.tkb) return;
  const msg = VT[LANG] || VT.ru;
  if (!navigator.mediaDevices || !window.MediaRecorder) return alert(msg[1]);
  const rec = VR = { id: S.tk.id, parts: [], send: false };
  let stream;
  try {stream = await vMic();stream.getTracks().forEach((x) => {x.enabled = true;});} catch (e) {VR = null;return alert(msg[0]);}
  if (VR !== rec || S.view != "tk" || S.tk.id != rec.id) {if (VR === rec) VR = null;vIdle();return;}
  try {
    const type = ["audio/mp4", "audio/webm;codecs=opus", "audio/ogg;codecs=opus"].find((x) => MediaRecorder.isTypeSupported(x));
    rec.mr = new MediaRecorder(stream, type ? { mimeType: type, audioBitsPerSecond: 32000 } : {});
    rec.mr.ondataavailable = (e) => {if (e.data.size) rec.parts.push(e.data);};
    rec.mr.onstop = () => {vIdle();vDone(rec);};
    rec.mr.start();
  } catch (e) {VR = null;vRelease();return alert(msg[1]);}
  rec.t0 = Date.now();vUI(true, "0:00");
  rec.timer = setInterval(() => {
    const s = Math.floor((Date.now() - rec.t0) / 1000);
    if (S.view != "tk" || S.tk.id != rec.id) return vStop(false);
    if (s >= VMAX) return vStop(true);
    vUI(true, Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"));
  }, 500);
}
function vStop(send) {
  const rec = VR;if (!rec) return;
  VR = null;rec.send = send;clearInterval(rec.timer);vUI(false);
  if (rec.mr && rec.mr.state != "inactive") rec.mr.stop();
}
async function vDone(rec) {
  if (!rec.send || !rec.parts.length) return;
  const sec = Math.max(1, Math.round((Date.now() - rec.t0) / 1000)), type = (rec.mr.mimeType || rec.parts[0].type || "audio/webm").split(";")[0];
  S.tkb = 1;const m = $("#mic");if (m) m.disabled = true;
  try {
    const url = API + (S.u.admin ? "/api/admin/ticket/voice" : "/api/ticket/voice") + "?id=" + rec.id + "&sec=" + sec;
    const r = await (await fetch(url, { method: "POST", headers: { ...vHead(), "Content-Type": type }, body: new Blob(rec.parts, { type }) })).json();
    if (!r || r.error) alert(t(r && r.error == "limit" ? "tk_limit" : r && r.error == "rate" ? "tk_rate" : "tk_err"));
    else if (S.view == "tk" && S.tk.id == rec.id) await openTk(r.id);
  } catch (e) {alert(t("tk_err"));} finally {S.tkb = 0;const m2 = $("#mic");if (m2) m2.disabled = false;}
}
async function vPlay(btn, mid) {
  btn.disabled = true;
  try {
    if (!VURL[mid]) {
      const r = await fetch(API + "/api/ticket/audio?mid=" + mid, { headers: vHead() });
      if (!r.ok) throw 0;
      const b = await r.blob(), h = new Uint8Array(await b.slice(0, 8).arrayBuffer());
      const type = h[0] == 0x1a ? "audio/webm" : h[0] == 0x4f ? "audio/ogg" : "audio/mp4";
      VURL[mid] = URL.createObjectURL(new Blob([b], { type }));
    }
    const a = document.createElement("audio");a.controls = true;a.src = VURL[mid];a.className = "vaud";
    btn.replaceWith(a);a.play().catch(() => {});
  } catch (e) {btn.disabled = false;alert(t("tk_err"));}
}
async function tkClose() {const r = await api("/api/admin/ticket/close", { id: S.tk.id });if (r && r.ok) go("sup");else alert(t("tk_err"));}
setInterval(async () => {if (document.hidden || !S.u || S.locked) return;const v = S.view,A = !!S.u.admin;
  if (v == "ntf") {if (await pull(v)) {redraw(v);await ntSeen();}} else
  if (v == "menu" || v == "set") {const k = () => (S.u.sup_unread || 0) + "/" + (S.u.notif_unread || 0),o = k();await refreshMe();if (k() != o && S.view == v) render();} else
  if (v == "sup") {const r = await api(A ? "/api/admin/tickets" : "/api/tickets");if (r && r.items && S.view == "sup") {const o = JSON.stringify(S.sup.items);S.sup = r;if (JSON.stringify(r.items) != o) render();}} else
  if (v == "tk" && S.tk && S.tk.id) {const r = await api((A ? "/api/admin/ticket?id=" : "/api/ticket?id=") + S.tk.id);if (r && !r.error && S.view == "tk" && S.tk.id == r.id && (r.msgs.length != S.tk.msgs.length || r.status != S.tk.status)) {S.tk = r;const e = $("#tkm");if (e) {e.innerHTML = tkMsgs();tkScroll();}}}
}, 12000);

// ---------- PROMOKOD: MIJOZ ----------
const PM_ERR = { notfound: "promo_bad", expired: "promo_exp", used_up: "promo_used", already: "promo_already", locked: "promo_locked", rate: "tk_rate", bad: "err" };
function closePromo() {const o = document.getElementById("pmo");if (o) o.remove();}
function openPromo() {closePromo();const o = document.createElement("div");o.id = "pmo";o.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,.78);z-index:30;display:flex;align-items:center;justify-content:center;padding:20px";o.onclick = (e) => {if (e.target === o) closePromo();};
  o.innerHTML = `<div style="background:var(--card);border:1px solid var(--line);border-radius:34px;padding:34px 24px 24px;width:100%;max-width:460px;text-align:center"><div style="font-size:54px;line-height:1;margin-bottom:14px">🎁</div><h2 style="font-size:26px;margin-bottom:10px">${t("promo_title")}</h2><p style="color:var(--mut);font-size:16px;line-height:1.5;margin-bottom:18px">${t("promo_hint")}</p><input id="pm_in" placeholder="${t("promo_ph")}" maxlength="32" autocapitalize="characters" autocomplete="off" spellcheck="false" style="text-align:center;letter-spacing:2px;text-transform:uppercase;font-weight:700"><div id="pm_msg" style="min-height:22px;margin:12px 0 14px;font-size:15px;font-weight:600"></div><button class="btn" id="pm_btn" onclick="sendPromo()">${t("promo_btn")}</button><button class="btn" style="background:transparent;color:var(--mut);margin-top:6px" onclick="closePromo()">${t("promo_close")}</button></div>`;
  document.body.appendChild(o);const i = $("#pm_in");i.addEventListener("keydown", (e) => {if (e.key == "Enter") sendPromo();});setTimeout(() => i.focus(), 60);}
async function sendPromo() {const inp = $("#pm_in"),b = $("#pm_btn"),m = $("#pm_msg");if (!inp || !b || b.disabled) return;const code = inp.value.trim().toUpperCase();if (!code) return;
  b.disabled = true;m.style.color = "var(--mut)";m.textContent = t("checking");
  const r = await api("/api/promo", { code });if (!$("#pmo")) return;
  if (r && r.ok) {S.u.balance = r.balance;S._me = 0;closePromo();render();modal(t("promo_ok"), t("promo_got").replace("{n}", fmt(r.amount) + " " + t("cur")), t("gotit"), null, '<span style="font-size:68px;line-height:1">🎁</span>');return;}
  b.disabled = false;if (r && r.error == "busy") {m.textContent = "";return;}
  m.style.color = "var(--bad)";m.textContent = t(PM_ERR[r && r.error] || "err");}

// ---------- ADMIN: PROMOKODLAR ----------
const AP0 = () => ({ items: [], f: { code: "", amount: "", max: "", days: "" } });
async function admPromoOpen() {const r = await api("/api/admin/promos");if (!(r && r.ok)) return alert(t("err"));S.adp = S.adp || AP0();S.adp.items = r.items;go("adp");}
async function admPromoReload() {const r = await api("/api/admin/promos");if (r && r.ok) {S.adp.items = r.items;if (S.view == "adp") {const y = scrollY;render();scrollTo(0, y);}}}
function adpF(k, v) {S.adp.f[k] = v;}
function adp() {const A = S.adp || AP0(),f = A.f;
  const row = (p, i) => {const lim = p.used >= p.max,st = !p.active ? '<span style="color:#f87171">o\'chirilgan</span>' : p.expired ? '<span style="color:#f59e0b">muddati tugagan</span>' : lim ? '<span style="color:#f59e0b">limit tugagan</span>' : '<span style="color:#22c993">faol</span>';
    return `<div class="card" style="${p.active ? "" : "opacity:.65"}"><div class="flex" style="align-items:center"><div style="flex:1;min-width:0"><b style="font-size:19px;letter-spacing:1px;word-break:break-all">${esc(p.code)}</b><br><small style="color:var(--mut)">+${fmt(p.amount)} ${t("cur")} · ${p.used}/${p.max} · ${p.expires ? "gacha " + esc(p.expires) : "muddatsiz"}</small><br><small>${st}</small></div><div class="sw ${p.active ? "" : "off"}" onclick="admPromoTog(${i})" title="Yoqish / o'chirib qo'yish"></div></div><div class="flex" style="margin-top:12px"><button class="btn" style="background:#2a2150;padding:11px;font-size:14px" onclick="admPromoUsers(${p.id})">👥 Kim ishlatdi</button><button class="btn" style="background:#3a1f1f;padding:11px;font-size:14px;flex:none;width:64px" onclick="admPromoDel(${i})">🗑</button></div></div>`;};
  return admBack("adm", "🎁 Promokodlar") + `<div class="card"><div class="lbl" style="margin-top:0">YANGI PROMOKOD</div>
  <small style="color:var(--mut)">Kod (bo'sh qoldirsangiz o'zi yaratiladi)</small><input value="${esc(f.code)}" maxlength="32" autocapitalize="characters" autocomplete="off" placeholder="masalan: YANGIYIL" oninput="adpF('code',this.value)" style="text-transform:uppercase;margin-bottom:10px">
  <div class="flex"><div style="flex:1"><small style="color:var(--mut)">Summa (${t("cur")})</small><input type="number" inputmode="decimal" min="0" step="0.5" value="${esc(f.amount)}" oninput="adpF('amount',this.value)"></div><div style="flex:1"><small style="color:var(--mut)">Necha kishi</small><input type="number" inputmode="numeric" min="1" step="1" value="${esc(f.max)}" oninput="adpF('max',this.value)"></div></div>
  <small style="color:var(--mut);display:block;margin-top:10px">Necha kun amal qiladi (0 yoki bo'sh = cheksiz)</small><input type="number" inputmode="numeric" min="0" step="1" value="${esc(f.days)}" oninput="adpF('days',this.value)" style="margin-bottom:12px">
  <small style="color:var(--mut);display:block;margin-bottom:12px">Eslatma: har bir mijoz bitta kodni faqat 1 marta ishlata oladi. Umumiy xarajat = summa × necha kishi.</small>
  <button class="btn" id="pc_btn" onclick="admPromoCreate()">Yaratish</button></div>
  <div class="lbl">PROMOKODLAR (${A.items.length})</div>${A.items.map(row).join("") || '<p class="hem">Hozircha promokod yo\'q</p>'}`;}
async function admPromoCreate() {const f = S.adp.f,b = $("#pc_btn");if (!(+f.amount > 0) || !(+f.max >= 1)) return alert("Summa va nechta kishi ishlata olishini kiriting");
  if (b) b.disabled = true;const r = await api("/api/admin/promo/create", { code: f.code, amount: +f.amount, max: +f.max, days: +f.days || 0 });if (b) b.disabled = false;
  if (r && r.ok) {S.adp.f = { code: "", amount: "", max: "", days: "" };try {var _navigator$clipboard3;(_navigator$clipboard3 = navigator.clipboard) === null || _navigator$clipboard3 === void 0 || _navigator$clipboard3.writeText(r.code);} catch (e) {}toast("✅ " + r.code);await admPromoReload();render();} else alert(r && r.msg || t("err"));}
async function admPromoTog(i) {const p = S.adp.items[i];if (!p) return;const r = await api("/api/admin/promo/toggle", { id: p.id, active: !p.active });if (r && r.ok) {p.active = !p.active;const y = scrollY;render();scrollTo(0, y);} else alert(t("err"));}
async function admPromoDel(i) {const p = S.adp.items[i];if (!p) return;const msg = "«" + p.code + "» o'chirilsinmi? Ishlatganlar tarixi ham o'chadi, va shu kodni qayta yaratsangiz hamma yana ishlata oladi. Odatda o'chirib qo'yish (o'ng tugma) yetarli.";
  const go2 = async (ok) => {if (!ok) return;const r = await api("/api/admin/promo/delete", { id: p.id });if (r && r.ok) admPromoReload();else alert(t("err"));};
  if (tg && tg.showConfirm) tg.showConfirm(msg, go2);else go2(confirm(msg));}
async function admPromoUsers(id) {const r = await api("/api/admin/promo/users?id=" + id);if (!(r && r.ok)) return alert(t("err"));
  const l = r.items.map((x) => (x.name || x.uid) + (x.username ? " @" + x.username : "") + " · +" + fmt(x.amount) + " · " + x.date).join("\n");alert(l || "Hali hech kim ishlatmagan");}


let _pgT;function pgIn() {const e = document.getElementById("app");if (!e) return;e.classList.remove("in");void e.offsetWidth;e.classList.add("in");clearTimeout(_pgT);_pgT = setTimeout(() => e.classList.remove("in"), 700);}

/* ===== AKKAUNT BOZORI ===== */
const MKSRC = ["Google", "Facebook", "Apple ID", "Supercell ID", "VK", "Telegram", "Email", "Garena", "Twitter/X"],MKREG = ["Tajikistan", "Russia", "Uzbekistan", "Kazakhstan", "Global", "Europe", "Asia", "USA"];
async function mkLoad() {var _S$u;if ((_S$u = S.u) !== null && _S$u !== void 0 && _S$u.tenant) return;const r = await api("/api/mk/list");if (r !== null && r !== void 0 && r.ok) {S.mk = r.items;S.mkc = r;if (S.view == "games" || S.view == "menu") render();} else if (!S.mk) {S.mk = [];if (S.view == "menu") render();}}
function mkTop() {var _S$u2;if ((_S$u2 = S.u) !== null && _S$u2 !== void 0 && _S$u2.tenant) return "";return `<div class="mkbar"><button class="btn" onclick="mkNew()">➕ ${t("mk_sell")}</button><button class="btn sec" onclick="mkMine()">📦 ${t("mk_mine")}</button></div>`;}
function mkGame(x) {return x.game && MKGM[x.game] ? MKGM[x.game][0] : (x.title || "").split(" · ")[0];}
function mkRows(x, full) {const r = (k, v) => `<div class="mkrow"><span>${t(k)}</span><b>${v}</b></div>`;
  return r("mk_l_game", esc(mkGame(x))) + r("mk_l_level", esc(x.level || "—")) + r("mk_l_src", esc(x.source)) + r("mk_reg", "🌍 " + esc(x.region)) + r("mk_l_price", `<span class="mkp">${fmt(x.price)} TJS</span>`) + (x.descr ? `<div class="mkdesc${full ? " full" : ""}"><span>${t("mk_l_desc")}:</span> ${esc(x.descr)}</div>` : "");}
function mkCards() {return (S.mk || []).map((x) => `<div class="card mk" onclick="mkOpen(${x.id})"><div class="mkcov"><img loading="lazy" src="/mkimg/${x.id}/0" onerror="this.remove()"><span class="mkn">📷 ${x.n}</span></div><div class="mkinf">${mkRows(x)}</div></div>`).join("");}
function mkOpen(id) {S.mkd = (S.mk || []).find((x) => x.id == id);if (S.mkd) go("mkd");}
function mkd() {const x = S.mkd;if (!x) return "";const g = Array.from({ length: Math.max(0, x.n - 1) }, (_, i) => `<img src="/mkimg/${x.id}/${i + 1}" loading="lazy" onerror="this.remove()">`).join("");
  return `<h1 style="margin:10px 0 16px;font-size:22px">${esc(x.title)}</h1><div class="mkcov big"><img src="/mkimg/${x.id}/0" onerror="this.remove()"></div>
  <div class="card" style="margin-top:12px">${mkRows(x, 1)}</div>${g ? `<div class="lbl">${t("mk_shots")}</div><div class="mkg">${g}</div>` : ""}
  ${x.mine ? `<div class="card" style="text-align:center;color:var(--mut);margin-top:12px">${t("mk_own")}</div>` : `<button class="btn" style="margin-top:16px" onclick="mkBuy(${x.id})">${t("mk_buy")} · ${fmt(x.price)} TJS</button><p style="text-align:center;color:var(--mut);font-size:12px;margin:10px 0 0">${t("mk_buyhint")}</p>`}`;}
function mkBuy(id) {const x = S.mkd;modal(esc(x.title), t("mk_confirm").replace("{p}", fmt(x.price)), t("mk_buy"), async () => {const r = await api("/api/mk/buy", { id });
    if (r !== null && r !== void 0 && r.ok) {if (S.u) S.u.balance = r.balance;mkLoad();modal("✅ " + esc(r.title), `${t("mk_data")}:<br><b style="user-select:all;word-break:break-all">${esc(r.secret)}</b>`, "OK", () => go("games"));S.tab = "acc";} else
    if ((r === null || r === void 0 ? void 0 : r.error) == "money") {alert(t("mk_money"));go("topup");} else if ((r === null || r === void 0 ? void 0 : r.error) == "gone") {alert(t("mk_gone"));mkLoad();go("games");} else if ((r === null || r === void 0 ? void 0 : r.error) == "own") alert(t("mk_own"));else if ((r === null || r === void 0 ? void 0 : r.error) != "busy") alert(t("err"));});}
const MKN = 7,MKGM = { ff: ["Free Fire", "🔥"], pubg: ["PUBG", "🎯"] };
function mkInit() {return S.mkf || (S.mkf = { step: 1, cover: "", game: "", level: "", region: "", price: "", images: [], descr: "", source: "", login: "", pass: "" });}
function mkNew() {S.mkf = null;mkInit();go("mkn");}
function mkSave() {const f = S.mkf;if (!f) return;for (const k of ["level", "region", "price", "descr", "source", "login", "pass"]) {const e = $("#mk_" + k);if (e) f[k] = e.value;}}
function mkChip(k, v) {const e = $("#mk_" + k);if (e) {e.value = v;mkSave();}}
function mkn() {var _S$mkc$fee, _S$mkc;const f = mkInit(),s = f.step,pct = Math.round(s / MKN * 100),fee = (_S$mkc$fee = (_S$mkc = S.mkc) === null || _S$mkc === void 0 ? void 0 : _S$mkc.fee) !== null && _S$mkc$fee !== void 0 ? _S$mkc$fee : 10,p = +f.price || 0;let b = "";
  if (s == 1) b = `<h2 class="mkq">${t("mk_q_game")}</h2><div class="mkgms">${Object.entries(MKGM).map(([k, v]) => `<div class="mkgm${f.game == k ? " on" : ""}" onclick="mkG('${k}')"><span>${v[1]}</span><b>${v[0]}</b></div>`).join("")}</div>`;
  if (s == 2) b = `<h2 class="mkq">${t("mk_q_lvlreg")}</h2><div class="lbl">${t("mk_level")}</div><input id="mk_level" type="number" inputmode="numeric" maxlength="10" value="${esc(f.level)}" placeholder="60"><div class="lbl">${t("mk_reg")}</div><input id="mk_region" maxlength="40" value="${esc(f.region)}" placeholder="Tajikistan"><div class="mkchips">${MKREG.map((x) => `<a onclick="mkChip('region','${x}')">${x}</a>`).join("")}</div>`;
  if (s == 3) b = `<h2 class="mkq">${t("mk_q_price")}</h2><input id="mk_price" type="number" inputmode="decimal" value="${esc(f.price)}" placeholder="100" oninput="mkFee()"><div id="mkfee" class="amh" style="margin-top:8px">${p ? t("mk_fee").replace("{f}", fee).replace("{g}", fmt(p * (100 - fee) / 100)) : ""}</div>`;
  if (s == 4) b = `<h2 class="mkq">${t("mk_q_photos")}</h2><div class="lbl">${t("mk_cover")}</div>${f.cover ? `<div class="mkcov big"><img src="${f.cover}"><b class="mkx" onclick="mkRmCover()">✕</b></div>` : `<label class="mkcovadd">＋<small>${t("mk_cover_h")}</small><input type="file" accept="image/*" hidden onchange="mkCover(this)"></label>`}<div class="lbl">${t("mk_shots")} (${f.images.length}/10)</div><div class="mkths">${f.images.map((u, i) => `<div class="mkth"><img src="${u}"><b onclick="mkRm(${i})">✕</b></div>`).join("")}${f.images.length < 10 ? `<label class="mkadd">＋<input type="file" accept="image/*" multiple hidden onchange="mkPick(this)"></label>` : ""}</div>`;
  if (s == 5) b = `<h2 class="mkq">${t("mk_q_desc")}</h2><textarea id="mk_descr" rows="5" maxlength="600" placeholder="${t("mk_desc_ph")}">${esc(f.descr)}</textarea>`;
  if (s == 6) b = `<h2 class="mkq">${t("mk_q_src")}</h2><input id="mk_source" maxlength="40" value="${esc(f.source)}" placeholder="Google, Facebook..."><div class="mkchips">${MKSRC.map((x) => `<a onclick="mkChip('source','${x}')">${x}</a>`).join("")}</div>`;
  if (s == 7) b = `<h2 class="mkq">${t("mk_q_login")}</h2><div class="lbl">${t("mk_login")}</div><input id="mk_login" maxlength="120" autocomplete="off" value="${esc(f.login)}" placeholder="name@gmail.com"><div class="lbl">${t("mk_pass")}</div><input id="mk_pass" maxlength="120" autocomplete="off" value="${esc(f.pass)}"><div class="amh" style="margin-top:10px">🔒 ${t("mk_sec_h")}</div>`;
  return `<div class="mkprog"><div class="mkbx"><i style="width:${pct}%"></i></div><small>${t("mk_step").replace("{n}", s).replace("{m}", MKN)} · <b>${pct}%</b></small></div>${b}
  <div class="mknav"><button class="btn sec" onclick="mkBack()">‹ ${t("mk_back")}</button>${s == 5 ? `<button class="btn sec" onclick="mkNext(1)">${t("mk_skip")}</button>` : ""}${s != 1 ? `<button class="btn" onclick="mkNext()">${s == MKN ? t("mk_send") : t("mk_next")} ${s == MKN ? "" : "›"}</button>` : ""}</div>`;}
function mkG(k) {const f = mkInit();f.game = k;f.step = 2;render();scrollTo(0, 0);}
function mkBack() {mkSave();const f = mkInit();if (f.step > 1) {f.step--;render();scrollTo(0, 0);} else go("games");}
function mkFee() {var _S$mkc$fee2, _S$mkc2;const p = +$("#mk_price").value || 0,fee = (_S$mkc$fee2 = (_S$mkc2 = S.mkc) === null || _S$mkc2 === void 0 ? void 0 : _S$mkc2.fee) !== null && _S$mkc$fee2 !== void 0 ? _S$mkc$fee2 : 10;$("#mkfee").textContent = p ? t("mk_fee").replace("{f}", fee).replace("{g}", fmt(p * (100 - fee) / 100)) : "";}
function mkNext(skip) {var _S$mkc$min, _S$mkc3, _S$mkc$max, _S$mkc4;mkSave();const f = mkInit(),s = f.step,mn = (_S$mkc$min = (_S$mkc3 = S.mkc) === null || _S$mkc3 === void 0 ? void 0 : _S$mkc3.min) !== null && _S$mkc$min !== void 0 ? _S$mkc$min : 5,mx = (_S$mkc$max = (_S$mkc4 = S.mkc) === null || _S$mkc4 === void 0 ? void 0 : _S$mkc4.max) !== null && _S$mkc$max !== void 0 ? _S$mkc$max : 5000;
  if (s == 2 && (!/^\d{1,5}$/.test(f.level.trim()) || f.region.trim().length < 2)) return alert(t("mk_v2"));
  if (s == 3) {const p = +f.price;if (!p || p < mn || p > mx) return alert(t("amt_range").replace("{min}", mn).replace("{max}", mx));}
  if (s == 4 && !f.cover) return alert(t("mk_v4"));
  if (s == 6 && f.source.trim().length < 2) return alert(t("mk_v6"));
  if (s == 7) return mkSend();
  f.step++;render();scrollTo(0, 0);}
function mkComp(file) {return new Promise((ok, no) => {const im = new Image(),u = URL.createObjectURL(file);im.onload = () => {const k = Math.min(1, 1280 / Math.max(im.width, im.height)),c = document.createElement("canvas");c.width = Math.round(im.width * k);c.height = Math.round(im.height * k);c.getContext("2d").drawImage(im, 0, 0, c.width, c.height);URL.revokeObjectURL(u);ok(c.toDataURL("image/jpeg", .78));};im.onerror = () => {URL.revokeObjectURL(u);no();};im.src = u;});}
async function mkPick(el) {const f = mkInit(),fs = [...el.files].slice(0, 10 - f.images.length);for (const x of fs) {try {f.images.push(await mkComp(x));} catch (e) {}}render();}
async function mkCover(el) {const x = el.files[0];if (!x) return;try {mkInit().cover = await mkComp(x);} catch (e) {}render();}
function mkRmCover() {mkInit().cover = "";render();}
function mkRm(i) {mkInit().images.splice(i, 1);render();}
async function mkSend() {const f = mkInit();if (f.login.trim().length < 3 || f.pass.trim().length < 3) return alert(t("mk_v7"));
  const r = await api("/api/mk/new", { game: f.game, level: f.level, region: f.region, price: f.price, descr: f.descr, source: f.source, login: f.login, password: f.pass, cover: f.cover, images: f.images });
  if (r !== null && r !== void 0 && r.ok) {S.mkf = null;modal("✅", t("mk_sent"), "OK", () => mkMine());} else
  if ((r === null || r === void 0 ? void 0 : r.error) == "range") alert(t("amt_range").replace("{min}", r.min).replace("{max}", r.max));else if ((r === null || r === void 0 ? void 0 : r.error) == "limit") alert(t("mk_limit"));else if ((r === null || r === void 0 ? void 0 : r.error) == "fill" || (r === null || r === void 0 ? void 0 : r.error) == "imgs") alert(t("mk_fill"));else if ((r === null || r === void 0 ? void 0 : r.error) != "busy") alert(t("err"));}
async function mkMine() {const r = await api("/api/mk/mine");if (r !== null && r !== void 0 && r.ok) {S.mkm = r;go("mkm");}}
function mkm() {const r = S.mkm || { selling: [], bought: [] },st = (s) => `<span class="mkst ${s}">${t("mk_st_" + s)}</span>`;
  const sell = r.selling.map((x) => `<div class="card"><div style="display:flex;justify-content:space-between;gap:10px;align-items:center"><b>${esc(x.title)}</b>${st(x.status)}</div><div class="mkt" style="margin:8px 0"><span>${esc(x.source)}</span><span>🌍 ${esc(x.region)}</span><span>📷 ${x.n}</span></div><div style="display:flex;justify-content:space-between;align-items:center"><b class="mkp">${fmt(x.price)} TJS</b>${x.status == "pending" || x.status == "active" ? `<button class="btn sec" style="min-height:38px;padding:0 16px;font-size:14px" onclick="mkCancel(${x.id})">${t("mk_cancel")}</button>` : ""}</div></div>`).join("");
  const buy = r.bought.map((x) => `<div class="card"><b>${esc(x.title)}</b><div class="mkt" style="margin:8px 0"><span>${esc(x.source)}</span><span>🌍 ${esc(x.region)}</span></div><small>${t("mk_data")}</small><div style="user-select:all;word-break:break-all;margin-top:4px"><b>${esc(x.secret)}</b></div></div>`).join("");
  return `<h1 style="margin:10px 0 16px;font-size:22px">${t("mk_mine")}</h1><div class="lbl">${t("mk_selling")}</div>${sell || `<div class="card" style="text-align:center;color:var(--mut)">—</div>`}<div class="lbl">${t("mk_bought")}</div>${buy || `<div class="card" style="text-align:center;color:var(--mut)">—</div>`}`;}
async function mkCancel(id) {const r = await api("/api/mk/cancel", { id });if (r !== null && r !== void 0 && r.ok) {mkMine();mkLoad();}}

/* ===== ADMIN: to'ldirishlar ===== */
async function admTop() {S.at = S.at || { d: "today", dup: false, q: "", data: null };go("adt");adtLoad();}
async function adtLoad() {const A = S.at,r = await api("/api/admin/topups?d=" + A.d + "&q=" + encodeURIComponent(A.q || ""));if (r !== null && r !== void 0 && r.ok) {A.data = r;if (S.view == "adt") {const k = $("#adt_q");const v = k ? k.value : "",sel = k ? k.selectionStart : 0;render();const k2 = $("#adt_q");if (k2 && document.activeElement !== k2 && A.focus) {k2.focus();k2.setSelectionRange(sel, sel);}}}}
function adtSet(k, v) {S.at[k] = v;S.at.focus = 0;if (k == "d") S.at.data = null;render();if (k == "d") adtLoad();}
let _adtT;function adtQ(v) {S.at.q = v;S.at.focus = 1;clearTimeout(_adtT);_adtT = setTimeout(adtLoad, 350);}
function adt() {const A = S.at || (S.at = { d: "today", dup: false, q: "", data: null }),D = A.data;
  const seg = `<div class="seg" style="margin:0 0 12px">${[["today", "Bugun"], ["yesterday", "Kecha"], ["7", "7 kun"], ["30", "30 kun"]].map(([v, n]) => `<a class="${A.d == v ? "on" : ""}" onclick="adtSet('d','${v}')">${n}</a>`).join("")}</div>`;
  const flt = `<div style="display:flex;gap:8px;margin-bottom:12px"><input id="adt_q" placeholder="ID yoki ism" value="${esc(A.q || "")}" oninput="adtQ(this.value)" style="flex:1"><button class="btn ${A.dup ? "" : "sec"}" style="min-height:48px;padding:0 16px;font-size:14px;flex:none" onclick="adtSet('dup',!S.at.dup)">⚠️ Takror</button></div>`;
  if (!D) return admBack("adm", "💳 To'ldirishlar") + seg + flt + skel("cards", 4);
  const st = { done: ["Qabul", "#4ade80"], pending: ["Kutilmoqda", "#f5b301"], rejected: ["Rad", "#ef4444"], expired: ["Eskirdi", "#9ca3af"] };
  const list = D.items.filter((x) => !A.dup || x.dup).map((x) => {const s = st[x.status] || [x.status, "var(--mut)"];return `<div class="card" style="${x.dup ? "border-color:#ef4444" : ""}"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px"><b style="font-size:20px">${fmt(x.amount)} TJS</b><span class="mkst" style="color:${s[1]}">${s[0]}</span></div><div style="color:var(--mut);font-size:13px;margin-top:6px">${esc(x.ts)} · ${esc(x.method || "—")}</div><div style="margin-top:6px;font-size:14px">🆔 <b>${x.cid}</b> · ${esc(x.name || "—")} <small style="color:var(--mut)">TG ${x.uid}</small></div>${x.dup ? `<div style="margin-top:8px;color:#ef4444;font-size:13px;font-weight:700">${x.gap <= 30 ? "🔴 Takror! " : "⚠️ Takror bo'lishi mumkin: "}shu mijozga shu summa ${x.gap} daq. oralig'ida qayta qo'shilgan</div>` : ""}</div>`;}).join("");
  return admBack("adm", "💳 To'ldirishlar") + seg + `<div class="card" style="display:flex;justify-content:space-around;text-align:center"><div><b style="font-size:20px">${D.n}</b><br><small style="color:var(--mut)">qabul</small></div><div><b style="font-size:20px">${fmt(D.sum)}</b><br><small style="color:var(--mut)">TJS</small></div><div><b style="font-size:20px;color:${D.dups ? "#ef4444" : "inherit"}">${D.dups}</b><br><small style="color:var(--mut)">takror?</small></div></div>` + flt + (list || `<p style="text-align:center;color:var(--mut);margin-top:30px">—</p>`);}

/* ===== Yon menyu: "Sozlamalar" ko'rinishi (profil kartasi + guruhlangan ro'yxat) ===== */
const DR = { st: [], acts: [], el: null, key: null };
const drA = (f) => DR.acts.push(f) - 1;
const drAct = (i) => {const f = DR.acts[i];if (f) f();};
const DRT = { uz: ["Menyu", "Do'kon", "Boshqaruv"], tg: ["Меню", "Мағоза", "Идоракунӣ"], ru: ["Меню", "Магазин", "Управление"], en: ["Menu", "Shop", "Management"] };
function drNode(id) {
  const u = S.u,light = document.body.classList.contains("light"),R = (ic, label, o) => ({ ic, label, ...o }),to = (fn) => () => {drClose();fn();};
  const L = DRT[LANG] || DRT.uz,G = PFL[LANG] || PFL.uz;
  if (id == "games") return { title: t("all_games"), groups: [["", (S.cat.games || []).map((g) => ({ g, label: g.name, fn: to(() => openGame(g.id)) }))]] };
  if (id == "lang") return { title: t("lang"), groups: [["", LNG.map(([k, n]) => R("globe", n, { check: LANG == k, fn: async () => {await chLang(k);drClose();} }))]] };
  const mng = [];
  if (u.admin) mng.push(R("tools", "Admin panel", { fn: to(() => admOpen()) }));
  if (!window.TN || window.TN == "0") mng.push(R("users", pt("title"), { fn: to(plOpen) }));
  return { title: L[0], groups: [
    [G[0], [
      R("user", t("accounts"), { fn: to(() => {S.tab = "acc";go("menu");mkLoad();}) }),
      R("wallet", t("topup"), { fn: to(() => go("topup")) }),
      R("hist", t("history"), { fn: to(() => go("hist")) })]],
    [L[1], [
      R("pad", t("all_games"), { sub: "games", val: String((S.cat.games || []).length || "") }),
      R("pct", t("discounts"), { fn: to(() => go("friends")) }),
      R("gift", t("promo_title"), { fn: to(openPromo) }),
      R("star", t("reviews"), { fn: to(openReviews) })]],
    [G[1], [
      R("bell", t("notif"), { badge: u.notif_unread, fn: to(note) }),
      R("moon", t("night"), { tog: !light, fn: () => {toggleTheme();drPaint();} }),
      R("globe", t("lang"), { sub: "lang", val: (LNG.find((x) => x[0] == LANG) || [])[1] })]],
    [G[2], [
      R("chat", t("support"), { badge: u.sup_unread, fn: to(() => go("sup")) }),
      R("shield", t("security"), { fn: to(sec) })]],
    [L[2], mng]] };}
function drRow(r) {
  const on = r.fn ? `onclick="drAct(${drA(r.fn)})"` : `onclick="drPush('${r.sub}')"`;
  const ic = r.g ? `<span class="dr-ic dr-gi" style="background:${esc(r.g.color)}">${gi(r.g)}</span>` : `<span class="dr-ic">${I(r.ic, 20)}</span>`;
  const rt = r.tog !== undefined ? `<div class="sw ${r.tog ? "" : "off"}"></div>` : r.check ? `<span class="dr-chk">${I("check", 20)}</span>` : `${r.val ? `<span class="dr-val">${esc(r.val)}</span>` : ""}${r.badge ? sbd(r.badge) : ""}<span class="chv">${I("chev", 18)}</span>`;
  return `<a class="dr-row" ${on}>${ic}<b>${esc(r.label)}</b>${rt}</a>`;}
function drPane(id) {var _tg$initDataUnsafe6;
  const n = drNode(id),u = S.u,tu = (tg === null || tg === void 0 || (_tg$initDataUnsafe6 = tg.initDataUnsafe) === null || _tg$initDataUnsafe6 === void 0 ? void 0 : _tg$initDataUnsafe6.user) || { first_name: u.name || "" },nm = esc(((tu.first_name || "") + " " + (tu.last_name || "")).trim() || "—");
  const h = `<header class="dr-h"><button class="dr-back" onclick="drBack()" aria-label="${t("back") || "Back"}">${I("back", 22)}</button><b>${esc(n.title)}</b></header>`;
  const card = id == "root" ? `<div class="dr-card dr-prof"><div class="av">${tu.photo_url ? `<img src="${esc(tu.photo_url)}">` : ini(tu.first_name)}</div><div><b>${nm}</b><small>${fmt(u.balance)} ${t("cur")}</small></div><button class="dr-edit" onclick="drAct(${drA(() => {drClose();go("set");})})">${I("user", 16)}<span>${esc(t("profile"))}</span></button></div>` : "";
  const gs = n.groups.filter(([, rows]) => rows.length).map(([name, rows]) => `${name ? `<h4 class="dr-sec">${esc(name)}</h4>` : ""}<div class="dr-card">${rows.map(drRow).join("")}</div>`).join("");
  const out = id == "root" && u.web ? `<button class="dr-out" onclick="drAct(${drA(() => {drClose();webLogout();})})">${hi('<path d="M9 4H5v16h4M15 8l4 4-4 4M19 12H9"/>', 18)}<span>${esc(window.authT ? authT("logout") : "Log out")}</span></button>` : "";
  return `<section class="dr-pane" data-id="${id}">${h}<nav class="dr-list">${card}${gs}${out}</nav></section>`;}
function drOpen() {
  if (DR.el) return;DR.acts = [];DR.st = ["root"];
  const o = document.createElement("div");o.id = "dr";o.setAttribute("role", "dialog");o.setAttribute("aria-modal", "true");
  o.innerHTML = `<div class="dr-scrim" onclick="drClose()"></div><aside class="dr-panel"><div class="dr-view">${drPane("root")}</div></aside>`;
  document.body.appendChild(o);DR.el = o;document.body.style.overflow = "hidden";
  DR.key = (e) => {if (e.key == "Escape") DR.st.length > 1 ? drBack() : drClose();};addEventListener("keydown", DR.key);
  requestAnimationFrame(() => requestAnimationFrame(() => o.classList.add("open")));}
function drPush(id) {
  if (!DR.el) return;const view = DR.el.querySelector(".dr-view"),cur = view.lastElementChild,tmp = document.createElement("div");
  tmp.innerHTML = drPane(id);const pane = tmp.firstElementChild;pane.classList.add("from-r");view.appendChild(pane);DR.st.push(id);
  requestAnimationFrame(() => requestAnimationFrame(() => {pane.classList.remove("from-r");cur.classList.add("to-l");}));}
function drBack() {
  if (!DR.el) return;if (DR.st.length < 2) return drClose();
  const view = DR.el.querySelector(".dr-view"),top = view.lastElementChild,prev = top.previousElementSibling;DR.st.pop();
  top.classList.add("from-r");if (prev) prev.classList.remove("to-l");setTimeout(() => top.remove(), 300);}
function drPaint() {
  if (!DR.el) return;const top = DR.el.querySelector(".dr-view").lastElementChild,tmp = document.createElement("div");
  tmp.innerHTML = drPane(top.dataset.id);const y = top.querySelector(".dr-list").scrollTop;top.innerHTML = tmp.firstElementChild.innerHTML;top.querySelector(".dr-list").scrollTop = y;}
function drClose() {
  const o = DR.el;if (!o) return;DR.el = null;removeEventListener("keydown", DR.key);document.body.style.overflow = "";
  o.classList.remove("open");setTimeout(() => o.remove(), 280);}

/* ===== "Live pill": mijoz ilova ichida turganda yangi bildirishnoma tepadan chiqadi ===== */
const NP = { last: null, q: [], el: null, timer: 0, busy: false };
async function npPoll() {
  if (NP.busy || document.hidden || !S.u || S.locked) return;NP.busy = true;
  try {const r = await api("/api/notes");if (!r || r.error || !r.items) return;
    const top = r.items.length ? r.items[0].id : 0;
    if (NP.last === null) {NP.last = top;return;}   // ilova ochilganda eskilari qayta chiqmaydi
    const fresh = r.items.filter((x) => x.id > NP.last && !x.seen).reverse();NP.last = Math.max(NP.last, top);
    if (!fresh.length) return;
    S.nt = r;HAVE.ntf = 1;
    await refreshMe();   // balans va qo'ng'iroqcha raqami darrov yangilanadi
    if (S.view == "hist") await pull("hist");
    if (["menu", "set", "hist", "ntf"].includes(S.view)) redraw(S.view);
    if (S.view == "ntf") return ntSeen();   // ro'yxat ochiq turibdi: kapsula shart emas
    NP.q.push(...fresh.filter((x) => !(x.kind == "sup" && S.view == "tk" && S.tk && S.tk.id == x.ref)));npNext();
  } finally {NP.busy = false;}}
function npNext() {
  if (NP.el || !NP.q.length) return;
  const x = NP.q.shift(),L = NTF[LANG] || NTF.uz,[ic, cl] = NTI[x.kind] || ["bell", "inf"];
  const o = document.createElement("div");o.className = "np";o.setAttribute("role", "status");
  o.innerHTML = `<span class="np-ic ${cl}">${I(ic, 20)}</span><div><b>${esc(L[x.kind] || x.kind)}</b><p>${esc(ntText(x))}</p></div><span class="np-eq"><i></i><i></i><i></i><i></i></span>`;
  let y0 = null;
  o.ontouchstart = (e) => {y0 = e.touches[0].clientY;clearTimeout(NP.timer);};
  o.ontouchend = (e) => {if (y0 !== null && e.changedTouches[0].clientY - y0 < -18) return npHide();NP.timer = setTimeout(npHide, 4000);};
  o.onclick = () => {npHide();drClose();ntOpen(x.kind, x.ref);};
  document.body.appendChild(o);NP.el = o;
  requestAnimationFrame(() => requestAnimationFrame(() => o.classList.add("in")));
  setTimeout(() => o.classList.add("open"), 260);
  try {tg.HapticFeedback.notificationOccurred(cl == "bad" ? "warning" : "success");} catch (e) {}
  NP.timer = setTimeout(npHide, 5500);}
function npHide() {
  const o = NP.el;if (!o) return;clearTimeout(NP.timer);o.classList.remove("open");
  setTimeout(() => o.classList.remove("in"), 260);
  setTimeout(() => {o.remove();if (NP.el === o) NP.el = null;npNext();}, 560);}
setInterval(npPoll, 5000);setTimeout(npPoll, 2500);
document.addEventListener("visibilitychange", () => {if (!document.hidden) npPoll();});

/* Uzun nik bir qatorga sig'guncha kichrayadi; eng kichik o'lchamda ham sig'masa, to'liq ko'rinishi uchun pastga o'tadi */
function fitNick() {
  for (const e of document.querySelectorAll(".nk")) {
    const base = +(e.dataset.fs || (e.dataset.fs = parseFloat(getComputedStyle(e).fontSize)));
    e.style.whiteSpace = "nowrap";e.style.overflow = "hidden";e.style.fontSize = base + "px";
    let f = base;while (f > 10 && e.scrollWidth > e.clientWidth) e.style.fontSize = (f -= .5) + "px";
    if (e.scrollWidth > e.clientWidth) {e.style.whiteSpace = "normal";e.style.overflow = "visible";}}}
new MutationObserver(fitNick).observe(document.body, { childList: true, subtree: true });
addEventListener("resize", fitNick);
if (document.fonts) document.fonts.ready.then(fitNick);

// Balans katta bo'lsa summa o'zi kichrayadi (ko'z va yangilash belgilari bir qatorda qoladi)
(function () {let q = 0;
  function fit() {q = 0;const s = document.querySelector(".bcard .wsum");if (!s) return;
    s.style.removeProperty("font-size");let f = parseFloat(getComputedStyle(s).fontSize) || 28;
    while (s.scrollWidth > s.clientWidth + 1 && f > 11) {f -= 1;s.style.setProperty("font-size", f + "px", "important");}}
  const go = () => {if (!q) q = requestAnimationFrame(fit);};
  new MutationObserver(go).observe(document.body, { childList: true, subtree: true });
  addEventListener("resize", go);
})();

// Admin: mijozlar balansi har 5 soniyada o'zi yangilanadi
let auBusy = false;
async function auLive() {
  const v = S.view;
  if (auBusy || document.hidden || (v != "adu" && v != "adus")) return;
  if ([...document.querySelectorAll("input,textarea")].some((e) => e === document.activeElement || e.value !== e.defaultValue)) return;   // admin yozayotganda tegmaymiz
  auBusy = true;
  try {
    const A = S.au, D0 = S.aud;
    const url = v == "adu" ? A && `/api/admin/users?q=${encodeURIComponent(A.q)}&sort=${A.sort}&flt=${A.flt}` : D0 && "/api/admin/user?id=" + D0.u.id;
    if (!url) return;
    const key = v == "adu" ? JSON.stringify([A.q, A.sort, A.flt]) : "";
    const r = await api(url);
    if (!(r && r.ok) || S.view != v) return;
    let changed;
    if (v == "adu") {
      if (S.au !== A || JSON.stringify([A.q, A.sort, A.flt]) != key) return;
      changed = JSON.stringify([A.users, A.stats]) != JSON.stringify([r.users, r.stats]);
      Object.assign(A, { users: r.users, stats: r.stats });
    } else {
      if (S.aud !== D0) return;
      changed = JSON.stringify(D0) != JSON.stringify(r);
      S.aud = r;
    }
    if (changed) {const y = scrollY;render();scrollTo(0, y);}
  } catch (e) {} finally {auBusy = false;}
}
setInterval(auLive, 5000);
