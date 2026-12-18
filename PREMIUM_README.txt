PREMIUM DESIGN v4 — Donat / DIAVEX SHOP
=====================================

Fayllar:
  style.css  — asosiy Mini App stil (premium override qo‘shilgan)
  auth.css   — kirish ekrani + desktop stil (premium override qo‘shilgan)

Qanday o‘rnatish:
1. Loyihangizdagi eski style.css ni shu yangi style.css bilan almashtiring.
2. Eski auth.css ni shu yangi auth.css bilan almashtiring.
3. index.html da versiya query ni oshiring (cache tozalash uchun), masalan:
     /style.css?v=57
     /auth.css?v=6
4. Deploy qiling (Render yoki boshqa).

Nima o‘zgardi (xatosiz, layout buzilmaydi):
• Ranglar biroz boyitildi (purple #6d5bff / #9b7bff)
• Kartochkalar, tugmalar, inputlarga soft shadow + smooth hover
• Bottom nav — toza liquid-glass (blur + yumshoq border)
• Balans/hero kartochkalar — chiroyli gradient + yorug‘lik
• O‘yin tile’lari — hover’da lift + glow
• Auth ekrani — toza, premium kartochka va tugmalar
• Light mode ham yaxshilandi
• prefers-reduced-motion hisobga olingan

Eslatma:
Mavjud barcha class/selectorlar saqlangan. Faqat vizual qatlam yaxshilandi.
Agar biror joyda eski !important qoidalari ustunlik qilsa, brauzerda hard-refresh qiling (Ctrl+Shift+R).
