"""Bot "/" menyusi (main.py dan ajratilgan)."""
import logging
from aiogram.types import BotCommand, BotCommandScopeAllPrivateChats, BotCommandScopeChat, BotCommandScopeChatMember
import config as C, donatix as DX, tenant as TN

# ---------- "/" menyusi: har kim faqat o'ziga ruxsat etilgan buyruqlarni ko'radi ----------
CMD_USER = {
    "tg": ["Оғоз", "Иваз кардани забон", "Дастгирӣ", "Бекор кардан"],
    "ru": ["Запустить", "Сменить язык", "Поддержка", "Отмена"],
    "uz": ["Boshlash", "Tilni almashtirish", "Yordam", "Bekor qilish"],
    "en": ["Start", "Change language", "Support", "Cancel"],
}
CMD_ADMIN = [("pending", "Kutilayotgan buyurtma va to'lovlar"), ("support", "Mijozlar murojaatlari"), ("start", "Do'konni ochish"),
             ("excel", "Excel hisobot"), ("backup", "Baza zaxirasi"), ("chtest", "Kanalni tekshirish"), ("lang", "Tilni almashtirish"), ("cancel", "Bekor qilish")]
CMD_DX = [("dxpause", "Avtoni to'xtatish"), ("dxresume", "Avtoni yoqish"), ("dxsync", "Katalogni yangilash"), ("dxauto", "Avto sozlash"),
          ("dximport", "Mahsulot import"), ("dxcats", "Toifalar"), ("dxcat", "Toifani biriktirish"), ("dxfind", "Mahsulot qidirish"),
          ("dxset", "Mahsulotni bog'lash"), ("dxids", "Mahsulot ID lari"), ("dxraw", "Xom ma'lumot"), ("dxico", "Belgi qo'yish"), ("dxicons", "Belgilar")]
CMD_SUPER = [("ofis", "Ofis holati"), ("tn", "Mijoz botlar ro'yxati"), ("tnpause", "To'xtatish: ID"), ("tnresume", "Yoqish: ID"),
             ("tnfund", "Balans: ID summa"), ("tnmarkup", "Ustama: ID foiz"), ("tnmargin", "Standart ustama: foiz"), ("azlist", "Ta'minotchi ro'yxati")]
async def set_commands(t, bot_of):
    try:
        async with TN.use(t):
            b = bot_of(t); mk = lambda L: [BotCommand(command=c, description=d) for c, d in L]
            for code, names in CMD_USER.items():
                cmds = mk(zip(("start", "lang", "support", "cancel"), names))
                await b.set_my_commands(cmds, scope=BotCommandScopeAllPrivateChats(), language_code=None if code == "tg" else code)
            adm = CMD_ADMIN + (CMD_DX if DX.enabled() else []) + (CMD_SUPER if t.id == 0 else [])
            await b.set_my_commands(mk(adm), scope=BotCommandScopeChat(chat_id=C.ADMIN_ID))
            office_id = getattr(C, "OFFICE_CHAT_ID", 0)
            if t.id == 0 and office_id:   # Ofis guruhi: faqat adminning o'ziga ko'rinadi
                await b.set_my_commands(mk([x for x in adm if x[0] in ("pending", "ofis", "dxpause", "dxresume")]), scope=BotCommandScopeChatMember(chat_id=office_id, user_id=C.ADMIN_ID))
    except Exception: logging.exception("set_commands t%s", t.id)
