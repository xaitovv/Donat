# Donat bot
Render: Build `pip install -r requirements.txt`, Start `python main.py`.
Environment: BOT_TOKEN, ADMIN_ID, MINIAPP_URL (Render havolasi), CARD_NUMBER, CARD_HOLDER, SUPPORT_USERNAME

## O'yinchi ID ni tekshirish (ixtiyoriy)
Render -> Environment:
- IDCHECK_URL   = yetkazib beruvchi havolasi, masalan https://api.provider.com/check?game={game}&uid={id}&region={region}&key=KALIT
- IDCHECK_NICK  = javobdagi nik joyi (JSON yo'li), masalan data.nickname
- IDCHECK_GAMES = (ixtiyoriy) {"freefire":"ff","pubg":"pubgm"}
- IDCHECK_HEADERS = (ixtiyoriy) {"Authorization":"Bearer ..."}
Javob 404 bo'lsa ID yo'q hisoblanadi; boshqa xatoda "ID tasdiqlanmadi" ogohlantirishi chiqadi, buyurtma baribir berilishi mumkin.

## Donatix (avto yetkazib berish)
Render -> Environment:
- DONATIX_KEY = API kalit (faqat shu yerda, GitHub'ga yozmang)
- USD_TJS = 1 dollar necha somoni (tannarx tekshiruvi uchun, tavsiya etiladi)
- DX_MIN_BALANCE = Donatix balansi shundan kam bo'lsa ogohlantirish (dollarda, standart 5)
Botda (faqat admin): /dx /dxcats /dxfind matn /dxauto o'yin_id /dxset item_id REGION product_id /dxpause /dxresume

## Donatix katalogi (avto)
Botda (admin): /dxsync - Donatix'dan o'yinlar va paketlarni oladi (Free Fire, PUBG, Mobile Legends, Clash of Clans, Telegram Premium/Stars),
narxga ustama qo'shadi (DX_MARKUP, standart 27%), kursi USD_TJS. Keyin har 30 daqiqada o'zi yangilanadi.
Topilmasa: /dxcats so'z, /dxcat o'yin_id kategoriya_id, so'ng /dxsync o'yin_id. Tuzatish: /dxraw yo'l (masalan glory/regions)

## Chekni AI bilan tekshirish (ixtiyoriy)
Render -> Environment: ANTHROPIC_API_KEY (Claude API kaliti), AI_MODEL (ixtiyoriy). Chek adminga kelgach, tagiga AI natijasi qo'shiladi:
chek ekanligi, summa, qabul qiluvchi raqam, sana, tahrir belgilari. Qaror baribir adminda. Bir xil chek rasmi ikki marta qabul qilinmaydi.

## Majburiy obuna
Render -> Environment: REQUIRED_CHANNELS = @kanal1,@kanal2
Yopiq kanal: -1001234567890|https://t.me/+InviteKod|Kanal nomi  (vergul bilan ajrating)
Bot HAR BIR kanalda admin bo'lishi shart. Oqim: /start -> til -> obuna -> «Tekshirish» -> menyu. Obunasiz Mini App ham ochilmaydi (API 403).

## Admin panel qulfi (PIN / Face ID)
Hali ulanmagan: bazada funksiyalar bor, lekin server va ilova ulardan foydalanmaydi.

## Excel eksport va statistika
Admin panel -> Statistika: bugungi/haftalik/oylik daromad, kutilayotgan buyurtma-to'lovlar, eng ko'p sotilgan o'yinlar, Excel yuklab olish tugmalari.
Fayl har doim sizning shaxsiy Telegram chatingizga yuboriladi. Har Dushanba ertalab soat 9:00 da o'tgan haftalik hisobot o'zi yuboriladi.
Qo'lda: botga /excel 7  yoki  /excel 30  yoki  /excel all


## To'lov usullari
Render -> Environment:
- DCITY_PHONE = Dushanbe City telefon raqami (yagona to'lov usuli; eski DCITY_CARD ham ishlaydi)
- DCITY_HOLDER = karta egasi ismi (ixtiyoriy, bo'lmasa CARD_HOLDER olinadi)
Logotip: dc.png faylini qo'shsangiz (1024x1024) chiqadi, bo'lmasa «DC» belgisi ko'rinadi.

## Veb-sayt va kirish (Telegram / email kodi)
Mini App endi oddiy brauzerda ham ochiladi: sayt manzilini (Render URL) ochsangiz kirish ekrani chiqadi. Telegram ichida hammasi avvalgidek ishlaydi.

**Telegram bilan kirish:** BotFather'da `/setdomain` → botingizni tanlang → sayt domenini yozing (faqat `https`). Telegram orqali kirgan foydalanuvchi bot/Mini App'dagi **o'sha** akkauntga kiradi (balans va buyurtmalar umumiy).

**Email bilan kirish (6 xonali kod):** foydalanuvchi emailini yozadi, server unga kod yuboradi. Xat yuborish uchun quyidagilardan BITTASINI sozlang:
- **Brevo (tavsiya, HTTPS API — Render bepul tarifida ham ishlaydi):** brevo.com'da ro'yxatdan o'ting → *SMTP & API → API keys* dan kalit oling → *Senders & domains* da jo'natuvchi emailingizni tasdiqlang. Render'da: `BREVO_API_KEY` va `MAIL_FROM` (tasdiqlangan email), ixtiyoriy `MAIL_FROM_NAME`.
- **SMTP (masalan Gmail App Password):** `SMTP_HOST`, `SMTP_PORT` (465 yoki 587), `SMTP_USER`, `SMTP_PASS` (+ ixtiyoriy `MAIL_FROM`). Diqqat: Render bepul tarifi SMTP portlarini bloklashi mumkin.

Email sozlanmasa, saytda faqat Telegram tugmasi ko'rinadi. `WEB_SESSION_DAYS` — brauzer sessiyasi muddati (standart 30 kun; admin uchun 12 soat).

**Eslatmalar**
- Email orqali kirganlar uchun alohida akkaunt ochiladi (ID `5 000 000 000 000 000` dan boshlanadi). Telegram va email akkauntlari avtomatik birlashtirilmaydi.
- Kod 10 daqiqa amal qiladi; 5 marta xato kiritilsa, 15 daqiqaga bloklanadi; qayta yuborish 45 soniyadan keyin.
- Veb-foydalanuvchilar uchun telefon raqami va kanalga obuna talab qilinmaydi (bu Telegram'ga bog'liq). Ularga Telegram orqali xabar yuborilmaydi — buyurtma holati «Tarix» bo'limida ko'rinadi.


## Platforma rejimi (mijozlar o'z botini ulaydi) — 1–2-bosqich
Arxitektura: har bir mijoz (tenant) = o'z boti + o'z bazasi (`tenants/t<ID>.db`) + o'z sozlamalari. ID=0 — sizning o'z botingiz (avvalgidek, `data.db` va env).
Mijozlar ro'yxati, shifrlangan tokenlar va ulgurji balanslar `master.db` da.

Render → Environment (yangi):
- `TENANT_KEY` — tokenlarni shifrlash kaliti. Yaratish: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. **Yo'qotmang**: yo'qolsa mijoz tokenlari o'qilmaydi.
- `DATA_DIR` — **Render Disk** ulangan papka (masalan `/data`). MAJBURIY: bepul tarifda fayllar o'chib ketadi, `master.db` (mijozlar va ulgurji balans) yo'qolsa pul hisobi yo'qoladi.
- `PUBLIC_URL` — saytingiz manzili (https). Bo'lmasa `RENDER_EXTERNAL_URL` yoki `MINIAPP_URL` ishlatiladi. Mijoz botlari webhook orqali shu manzilga ulanadi: `/wh/<mijoz_id>/<maxfiy>`.

Xavfsizlik: `/dx...` buyruqlari (Donatix kaliti bilan ishlaydi) faqat sizning botingizda ishlaydi, mijoz botlarida o'chirilgan.
Mini App mijozni `?tn=<ID>` havolasi va `X-Tenant` sarlavhasi bilan aniqlaydi; `initData` imzosi har bir mijozning o'z tokeni bilan tekshiriladi.


### 3–5-bosqich: katalog, narxlar, mijoz paneli
- **Narx qavatlari:** sizning narxingiz = mijozga **ulgurji**. Mijoz sotuv narxini qo'yadi, lekin ulgurjidan past bo'lmaydi (server tekshiradi). Narx qo'ymasa: ulgurji + standart ustama (`/tnmargin`, boshlang'ich 10%).
- **Buyurtma:** xaridor mijozning kartasiga to'laydi, balansi to'ladi. Xaridor buyurtma berganda DIAVEX SHOP'da **oddiy buyurtma** yoziladi (egasi: mijozning DIAVEX SHOP hisobi), ulgurji narx mijozning DIAVEX SHOP balansidan yechiladi, sizga odatdagi buyurtma xabari keladi va Donatix'ga shu yerdan ketadi. Bajarilsa/bekor bo'lsa natija mijoz botidagi xaridorga o'zi uzatiladi (bekor bo'lsa ikkala tomonga pul qaytadi). Mijoz balansini asosiy botda odatdagi «Hisobni to'ldirish» bilan to'ldiradi. Mijoz faqat avto yetkaziladigan mahsulotlarni sota oladi.
- **Mijoz ulash:** asosiy bot Mini App → Sozlamalar → «🤖 O'z botingiz» (token, karta raqami, ulgurji balansni to'ldirish — platformadagi balansdan).
- **Mijoz admin paneli:** faqat narx, karta/qo'llab-quvvatlash va ulgurji balans. Nom, yashirish, yangi mahsulot, Donatix kodi, rasm — yo'q.
- **Sizning buyruqlaringiz** (faqat o'z botingizda): `/tn`, `/tnpause`, `/tnresume`, `/tnfund ID SUMMA` (mijoz egasining DIAVEX SHOP balansiga), `/tnmarkup ID FOIZ`, `/tnmargin FOIZ`.
- Majburiy obuna, do'stlar aksiyasi (bepul mahsulot) va `/dx...` buyruqlari mijoz botlarida o'chirilgan.


## Bepul bulut zaxirasi (Supabase Storage)
1. supabase.com da loyiha oching, Storage -> New bucket: `backup` (Public EMAS).
2. Render Environment: `SUPABASE_URL` (Project URL), `SUPABASE_KEY` (secret yoki service_role kalit, GitHub'ga yozmang).
3. Deploy. Baza o'zgarsa 30 soniya ichida yuklanadi, yangi serverda o'zi tiklanadi.
Eslatma: deploy paytidagi buyurtmalar yo'qolishi mumkin, shuning uchun faol buyurtma yo'q paytda deploy qiling.

## Google Drive zaxirasi
Google Apps Script orqali (`GDRIVE_URL`, `GDRIVE_KEY`, cloud.py) yoki OAuth orqali (`GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN`, gdrive.py).

## Xavfsizlik sozlamalari (muhim)
- `AUTH_SECRET` — uzun tasodifiy matn. Email kodlari va marketdagi akkaunt login/parollarini shifrlash uchun. Bir marta qo'ying, keyin o'zgartirmang (eski kalitlar ham o'qish uchun sinab ko'riladi, lekin yangi kalitga o'tishni rejalashtiring).
- Eski ochiq matndagi akkaunt ma'lumotlari birinchi ishga tushishda avtomatik shifrlanadi (`AUTH_SECRET`, `TENANT_KEY` yoki `BOT_TOKEN` bo'lsa).
- Bazani zaxiralash: `persist.py` / `gdrive.py` / `cloud.py`.

## Arxitektura (qisqa)
`main.py` — bot + veb-API + admin; `database.py` — SQLite (har mijoz alohida baza); `webauth.py` — brauzer orqali kirish (email kod); `donatix.py` — avto yetkazib berish; `tenant.py` / `platform_api.py` — ko'p mijozli platforma; `receipt_ai.py` — chek tekshiruvi.

## Test
`pip install -r requirements.txt pytest && pytest -q` (CI: `.github/workflows/ci.yml`, shu yerda `pip-audit` ham ishlaydi).


## Qo'shimcha muhit o'zgaruvchilari
`ALMAZ_KEY`, `ALMAZ_URL` (https tavsiya), `AZ_MIN_BALANCE`, `PROMO_END`, `PROMO_PCT`, `PROMO_MARKUP`,
`INIT_MAX_AGE` (Mini App sessiya muddati, soniya, standart 3600), `ICON_BASE`, `ICON_TPL`, `TOPUP_MIN`, `TOPUP_MAX`.
