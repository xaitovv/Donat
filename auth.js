/* Veb-sayt kirish ekrani: Telegram va email (bir martalik kod). Telegram ichida (initData bor) hech narsa qilmaydi. */
(()=>{
const TGW=window.Telegram&&window.Telegram.WebApp;
if(TGW&&TGW.initData)return;                     // Telegram Mini App — eski oqim
document.body.classList.add("web");

// Telegram'ga xos chaqiriqlar brauzerda hech narsa qilmaydi — oddiy brauzer analoglari bilan almashtiramiz
if(TGW){try{
  TGW.showAlert=(m,cb)=>{alert(m);cb&&cb()};
  TGW.showConfirm=(m,cb)=>cb(confirm(m));
  TGW.close=()=>{};
  TGW.openTelegramLink=u=>window.open(u,"_blank","noopener");
}catch(e){}}

const TX={
uz:{emailbtn:"Email orqali davom etish",recent:"Yaqinda ishlatilgan",or2:"yoki",terms:"Davom etib, siz {a} va {b}ni qabul qilasiz hamda {c} bilan tanishganingizni tasdiqlaysiz.",t_a:"Foydalanish shartlari",t_b:"Foydalanish siyosati",t_c:"Maxfiylik siyosati",soon:"Hujjat tez orada qo'shiladi",welcome:"Hisobingizga kiring",sub:"O'yin ID'ngizni kiriting va to'lang — donat akkauntingizga tushadi.",tgbtn:"Telegram orqali kirish",tghint:"Telegram orqali kirsangiz, bot va Mini App'dagi hisobingiz (balans, buyurtmalar) ochiladi.",or:"yoki email bilan",email:"Email manzilingiz",send:"Kodni yuborish",sent:"Kod yuborildi:",code:"6 xonali kod",verify:"Tasdiqlash",resend:"Kodni qayta yuborish",resendin:"Qayta yuborish ({s} s)",change:"Emailni o'zgartirish",spam:"Xat kelmasa, «Spam» papkasini tekshiring.",logout:"Chiqish",back:"Orqaga",
  e_code:"Kod noto'g'ri yoki muddati tugagan",e_mail:"Xat yuborib bo'lmadi. Keyinroq urinib ko'ring",e_email:"Email noto'g'ri kiritilgan",e_rate:"Juda ko'p urinish. Birozdan so'ng qayta urining",e_telegram:"Telegram orqali kirib bo'lmadi",e_net:"Tarmoq xatosi. Qayta urinib ko'ring",e_bad:"Xatolik yuz berdi. Qayta urinib ko'ring"},
tg:{emailbtn:"Идома бо email",recent:"Ба наздикӣ истифода шуд",or2:"ё",terms:"Бо идома додан шумо {a} ва {b}ро қабул мекунед, инчунин шиносоӣ бо {c}ро тасдиқ мекунед.",t_a:"Шартҳои истифода",t_b:"Сиёсати истифода",t_c:"Сиёсати махфият",soon:"Ҳуҷҷат ба зудӣ илова мешавад",welcome:"Ба ҳисоби худ ворид шавед",sub:"ID-и бозиро ворид кунед ва пардохт намоед — донат ба аккаунти шумо меояд.",tgbtn:"Воридшавӣ бо Telegram",tghint:"Тавассути Telegram ҳисоби шумо дар бот ва Mini App (баланс, фармоишҳо) кушода мешавад.",or:"ё бо email",email:"Суроғаи email",send:"Фиристодани код",sent:"Код фиристода шуд:",code:"Коди 6-рақама",verify:"Тасдиқ кардан",resend:"Дубора фиристодан",resendin:"Дубора фиристодан ({s} сония)",change:"Тағйири email",spam:"Агар нома наомад, ҷузвдони «Спам»-ро санҷед.",logout:"Баромад",back:"Бозгашт",
  e_code:"Код нодуруст аст ё муҳлаташ гузаштааст",e_mail:"Нома фиристода нашуд. Баъдтар кӯшиш кунед",e_email:"Email нодуруст ворид шудааст",e_rate:"Кӯшишҳо аз ҳад зиёд. Каме баъд кӯшиш кунед",e_telegram:"Тавассути Telegram ворид шудан муяссар нашуд",e_net:"Хатои шабака. Дубора кӯшиш кунед",e_bad:"Хато рух дод. Дубора кӯшиш кунед"},
ru:{emailbtn:"Продолжить по email",recent:"Недавно использовалось",or2:"или",terms:"Продолжая, вы принимаете {a} и {b}, а также подтверждаете ознакомление с {c}.",t_a:"Потребительские условия",t_b:"Политику использования",t_c:"Политикой конфиденциальности",soon:"Документ скоро появится",welcome:"Войдите в аккаунт",sub:"Введите ID игрока и оплатите — донат придёт на ваш игровой аккаунт.",tgbtn:"Войти через Telegram",tghint:"Через Telegram откроется ваш аккаунт из бота и Mini App (баланс, заказы).",or:"или по email",email:"Ваш email",send:"Отправить код",sent:"Код отправлен на",code:"Код из 6 цифр",verify:"Подтвердить",resend:"Отправить снова",resendin:"Отправить снова ({s} с)",change:"Изменить email",spam:"Нет письма? Проверьте папку «Спам».",logout:"Выйти",back:"Назад",
  e_code:"Неверный код или срок действия истёк",e_mail:"Не удалось отправить письмо. Попробуйте позже",e_email:"Неверный формат email",e_rate:"Слишком много попыток. Повторите чуть позже",e_telegram:"Не удалось войти через Telegram",e_net:"Ошибка сети. Попробуйте ещё раз",e_bad:"Произошла ошибка. Попробуйте ещё раз"},
en:{emailbtn:"Continue with email",recent:"Recently used",or2:"or",terms:"By continuing, you accept the {a} and {b}, and acknowledge the {c}.",t_a:"Consumer Terms",t_b:"Usage Policy",t_c:"Privacy Policy",soon:"This document is coming soon",welcome:"Sign in",sub:"Enter your player ID and pay — the top-up lands on your game account.",tgbtn:"Continue with Telegram",tghint:"Signing in with Telegram opens your bot & Mini App account (balance, orders).",or:"or with email",email:"Your email",send:"Send code",sent:"Code sent to",code:"6-digit code",verify:"Confirm",resend:"Resend code",resendin:"Resend ({s} s)",change:"Change email",spam:"No email? Check your spam folder.",logout:"Log out",back:"Back",
  e_code:"Wrong or expired code",e_mail:"Couldn't send the email. Try again later",e_email:"Invalid email address",e_rate:"Too many attempts. Try again shortly",e_telegram:"Telegram sign-in failed",e_net:"Network error. Please try again",e_bad:"Something went wrong. Please try again"}
};
const LNG=[["uz","O'zbek"],["tg","Тоҷикӣ"],["ru","Русский"],["en","English"]];
let lg=(()=>{const g=localStorage.getItem("lang")||(typeof LANG!=="undefined"?LANG:"");return TX[g]?g:"ru"})();
let onLogin=false;
const cur=()=>{const g=onLogin?lg:(typeof LANG!=="undefined"?LANG:lg);return TX[g]?g:"ru"};
const t=k=>(TX[cur()]||TX.ru)[k]||TX.en[k]||k;
window.authT=t;

const IC={
 mail:'<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="3"/><path d="m4 7.5 8 6 8-6"/></svg>',
 key:'<svg viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="9" rx="2.5"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>',
 gem:'<svg viewBox="0 0 24 24"><path d="M6 3h12l4 6-10 12L2 9z"/><path d="M2 9h20M9 3l3 6 3-6M12 21 9 9m3 12 3-12"/></svg>',
 tg:'<svg viewBox="0 0 24 24"><path d="M9.78 18.65l.28-4.23 7.68-6.92c.34-.31-.07-.46-.52-.19L7.74 13.3 3.64 12c-.88-.25-.89-.86.2-1.3l15.97-6.16c.73-.33 1.43.18 1.15 1.3l-2.72 12.81c-.19.91-.74 1.13-1.5.71L12.6 16.3l-1.99 1.93c-.23.23-.42.42-.83.42z"/></svg>',
 tgc:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="12" fill="#229ED9"/><path fill="#fff" d="m5.3 11.800 11.300-4.4c.53-.19 1 .13.82.93l-1.9 9.1c-.14.64-.53.8-1.07.5l-2.95-2.2-1.42 1.37c-.16.16-.29.29-.59.29l.2-3 5.500-4.95c.24-.21-.05-.33-.37-.12l-6.800 4.27-2.92-.91c-.64-.2-.65-.64.14-.94z"/></svg>',
 back:'<svg viewBox="0 0 24 24"><path d="m15 5-7 7 7 7"/></svg>'
};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

// Hujjat havolalari: tayyor bo'lgach shu yerga URL yozing
const DOCS={a:"",b:"",c:""};
const lastAuth=()=>{try{return localStorage.getItem("lastauth")||""}catch(e){return""}};
const saveAuth=m=>{try{localStorage.setItem("lastauth",m)}catch(e){}};
const badge=m=>lastAuth()===m?`<em class="au2-badge">${esc(t("recent"))}</em>`:"";
let CFG=null,step="start",busy=false,err="",email="",resendAt=0,tick=null,root=null;

async function post(path,body){
  try{
    const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Web":"1","X-Tenant":window.TN||"0"},body:JSON.stringify(body)});
    return await r.json();
  }catch(e){return{error:"net"}}
}
function setErr(k){err=k?(t("e_"+k)||t("e_bad")):"";const ef=document.getElementById("au-ef");if(ef)ef.classList.toggle("bad",!!err);const e=document.getElementById("au-e")||document.getElementById("au-te");if(e){e.textContent=err;e.classList.remove("shake");if(err){void e.offsetWidth;e.classList.add("shake")}}}
function syncBtn(){const b=document.getElementById("au-go");if(b)b.classList.toggle("busy",busy)}

/* ---------- chizish ---------- */
function shell(){
  const terms=esc(t("terms")).replace(/\{([abc])\}/g,(_,k)=>`<a href="${DOCS[k]||"#"}" data-doc="${k}" target="_blank" rel="noopener">${esc(t("t_"+k))}</a>`);
  root.innerHTML=`<div class="au2">
    <div class="au-lang">${LNG.map(([k,n])=>`<button type="button" data-l="${k}" class="${lg==k?"on":""}">${n}</button>`).join("")}</div>
    <div class="au2-box">
      <div class="au-soc" id="au-soc"><div class="au-skel"></div></div>
      <div class="au-or" id="au-or"><span>${t("or2")}</span></div>
      <form id="au-form" novalidate></form>
      <p class="au2-terms">${terms}</p>
    </div></div>`;
  root.querySelectorAll("[data-doc]").forEach(x=>x.onclick=e=>{if(!DOCS[x.dataset.doc]){e.preventDefault();alert(t("soon"))}});
  root.querySelectorAll(".au-lang button").forEach(b=>b.onclick=async()=>{lg=b.dataset.l;localStorage.setItem("lang",lg);try{if(typeof setLang==="function")await setLang(lg)}catch(e){}shell();drawForm();drawSocial()});
}
function drawForm(){
  const f=document.getElementById("au-form");if(!f)return;
  clearInterval(tick);
  if(step=="start"){
    if(CFG&&!CFG.email)return;
    f.innerHTML=`<button type="button" class="au2-btn au2-mail" id="au-open">${IC.mail}<span>${esc(t("emailbtn"))}</span>${badge("email")}</button>`;
    f.onsubmit=e=>e.preventDefault();
    document.getElementById("au-open").onclick=()=>{step="email";drawForm();const i=document.getElementById("au-em");if(i)i.focus()};
  }else if(step=="email"){
    f.innerHTML=`<div class="au-f${err?" bad":""}" id="au-ef"><label class="au-lb" for="au-em">${esc(t("email"))}</label><div class="au-fi"><span class="au-ic">${IC.mail}</span><input id="au-em" name="email" type="email" placeholder="name@example.com" autocomplete="email" maxlength="254" inputmode="email" autocapitalize="off" spellcheck="false" value="${esc(email)}" aria-describedby="au-e"></div></div>
      <div class="au-err" id="au-e" role="alert">${esc(err)}</div>
      <button class="au-go${busy?" busy":""}" id="au-go" type="submit"><span>${t("send")}</span><i class="au-spin"></i></button>`;
    f.onsubmit=sendCode;
  }else{
    f.innerHTML=`<p class="au-note">${t("sent")} <b>${esc(email)}</b></p>
      <label class="au-lb" for="au-code">${esc(t("code"))}</label>
      <div class="otp" id="otp"><input class="otp-in" id="au-code" name="code" type="text" inputmode="numeric" pattern="[0-9]*" placeholder="" autocomplete="one-time-code" maxlength="6" aria-label="code" autofocus>${[0,1,2,3,4,5].map(n=>`<i class="ob" style="--i:${n}"></i>`).join("")}</div>
      <div class="au-err" id="au-e" role="alert">${esc(err)}</div>
      <button class="au-go pri${busy?" busy":""}" id="au-go" type="submit"><span>${t("verify")}</span><i class="au-spin"></i></button>
      <div class="au-row"><button type="button" class="au-link" id="au-rs"></button><button type="button" class="au-link" id="au-ch">${t("change")}</button></div>
      <p class="au-hint">${t("spam")}</p>`;
    f.onsubmit=verify;
    const inp=f.elements.code;
    inp.oninput=()=>{if(busy){inp.value=inp.dataset.v||"";return}inp.value=inp.value.replace(/\D/g,"").slice(0,6);inp.dataset.v=inp.value;if(err)setErr("");otpPaint();if(inp.value.length==6)verify()};
    inp.onfocus=inp.onblur=otpPaint;otpPaint();
    setTimeout(()=>inp.focus(),50);
    document.getElementById("au-ch").onclick=()=>{step="email";err="";drawForm()};
    document.getElementById("au-rs").onclick=()=>{if(Date.now()>=resendAt)sendCode()};
    const rs=document.getElementById("au-rs");
    const upd=()=>{const s=Math.ceil((resendAt-Date.now())/1000);rs.disabled=s>0;rs.textContent=s>0?t("resendin").replace("{s}",s):t("resend")};
    upd();tick=setInterval(()=>{if(!document.getElementById("au-rs"))return clearInterval(tick);upd()},500);
  }
}

/* ---------- 6 ta katakli kod (domino effekti) ---------- */
function otpPaint(){const o=document.getElementById("otp");if(!o)return;const inp=o.querySelector("input"),v=inp.value,foc=document.activeElement===inp;
  o.querySelectorAll(".ob").forEach((b,i)=>{b.textContent=v[i]||"";b.classList.toggle("f",!!v[i]);b.classList.toggle("a",foc&&i==Math.min(v.length,5)&&v.length<6)})}
function otpState(k){const o=document.getElementById("otp");if(!o)return;o.classList.remove("bad","ok");void o.offsetWidth;if(k)o.classList.add(k)}
/* ---------- email kodi ---------- */
async function sendCode(ev){
  if(ev&&ev.preventDefault)ev.preventDefault();if(busy)return;
  const f=document.getElementById("au-form");
  if(step=="email"&&f&&f.elements.email)email=f.elements.email.value.trim().toLowerCase();
  if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email))return setErr("email");
  setErr("");busy=true;syncBtn();
  const r=await post("/api/auth/email/send",{email,lang:lg});
  busy=false;
  if(r&&r.ok){step="code";err="";resendAt=Date.now()+(r.wait||45)*1000;drawForm();return}
  syncBtn();setErr(["email","rate","mail","net"].includes(r&&r.error)?r.error:"bad");
}
async function verify(ev){
  if(ev&&ev.preventDefault)ev.preventDefault();if(busy)return;
  const f=document.getElementById("au-form"),code=f&&f.elements.code?f.elements.code.value.trim():"";
  if(!/^\d{6}$/.test(code))return setErr("code");
  setErr("");busy=true;syncBtn();
  const r=await post("/api/auth/email/verify",{email,code,lang:lg});
  if(r&&r.ok){saveAuth("email");otpState("ok");const b=document.querySelector("#au-go span");if(b)b.textContent="\u2713";setTimeout(()=>location.reload(),850);return}
  const bad=r&&r.error=="code";if(bad)otpState("bad");
  setTimeout(()=>{busy=false;syncBtn();const inp=document.querySelector("#otp input");if(inp){inp.value="";inp.dataset.v="";otpState("");otpPaint();inp.focus()}setErr(["code","rate","net"].includes(r&&r.error)?r.error:"bad")},bad?1100:0);
}

/* ---------- Telegram ---------- */
function loadScript(src){return new Promise((ok,no)=>{const s=document.createElement("script");s.src=src;s.async=true;s.onload=ok;s.onerror=no;document.head.appendChild(s)})}
async function drawSocial(){
  const box=document.getElementById("au-soc"),or=document.getElementById("au-or"),form=document.getElementById("au-form");
  if(!box)return;
  if(!CFG){try{CFG=await (await fetch("/api/auth/config",{headers:{"X-Web":"1","X-Tenant":window.TN||"0"}})).json()}catch(e){CFG={}}}
  if(!document.getElementById("au-soc"))return;
  const hasT=!!(CFG.tg&&CFG.tg_id),hasE=!!CFG.email;
  if(!hasE&&form){form.remove();if(or)or.remove()}          // email xizmati sozlanmagan bo'lsa, faqat Telegram
  if(!hasT){box.remove();if(or)or.remove();return}
  box.innerHTML=`<button type="button" class="au2-btn au2-tg" id="au-tg">${IC.tgc}<span>${esc(t("tgbtn"))}</span>${badge("telegram")}</button><div class="au-err" id="au-te" role="alert"></div>`;
  document.getElementById("au-tg").onclick=async()=>{
    try{if(!(window.Telegram&&window.Telegram.Login))await loadScript("https://telegram.org/js/telegram-widget.js?22")}catch(e){return setErr("telegram")}
    if(!(window.Telegram&&window.Telegram.Login&&window.Telegram.Login.auth))return setErr("telegram");
    window.Telegram.Login.auth({bot_id:CFG.tg_id,request_access:"write",lang:cur()},async u=>{
      if(!u)return;setErr("");
      const r=await post("/api/auth/telegram",{user:u,lang:lg});
      if(r&&r.ok){saveAuth("telegram");location.reload()}else setErr(r&&r.error=="rate"?"rate":"telegram");
    });
  };
}

window.showLogin=function(){
  if(root)return;
  try{localStorage.removeItem("dxboot")}catch(e){}
  onLogin=true;document.body.classList.add("onlogin");
  const sp=document.getElementById("splash");if(sp)sp.classList.add("hide");
  const nav=document.getElementById("nav");if(nav)nav.style.display="none";
  if(window.webBack)window.webBack(false);
  root=document.createElement("div");root.id="au";document.body.appendChild(root);
  document.body.style.overflow="hidden";
  if(localStorage.getItem("light"))document.body.classList.add("light");
  shell();drawForm();drawSocial();
};

/* ---------- ilova ichida: «Orqaga» tugmasi va chiqish ---------- */
window.webBack=function(show){
  let b=document.getElementById("au-back");
  if(!b){b=document.createElement("button");b.id="au-back";b.type="button";b.onclick=()=>window.goBack&&window.goBack();document.body.appendChild(b)}
  b.innerHTML=IC.back+"<span>"+esc(t("back"))+"</span>";
  b.classList.toggle("on",!!show);document.body.classList.toggle("hasback",!!show);
};
window.webLogout=async function(){
  try{localStorage.removeItem("dxboot")}catch(e){}
  try{await fetch("/api/auth/logout",{method:"POST",headers:{"X-Web":"1","X-Tenant":window.TN||"0"}})}catch(e){}
  location.reload();
};
})();
