import html as H
import io
import json as _json, urllib.request, urllib.error, urllib.parse
import re, math, hashlib
import receipt_ai as AI
from datetime import datetime, timezone, timedelta
import logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(filename)s:%(lineno)d %(message)s")   # xato joyi (fayl:qator) logning o'zida avtomatik chiqadi
log = logging.getLogger("donat")
import asyncio, base64, gzip, hmac, json, time
from urllib.parse import parse_qsl
from aiohttp import web
from aiogram import Bot, Dispatcher, F, BaseMiddleware
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.types import (Update, Message, CallbackQuery, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
                           InlineKeyboardButton, WebAppInfo, BufferedInputFile, FSInputFile, InputMediaDocument, InputMediaPhoto)
import config as C, database as D, donatix as DX, persist, gdrive as GD
import tenant as TN
from commands import set_commands
import webauth as WA, platform_api as PL
try: from aiogram.exceptions import TelegramRetryAfter
except Exception:
    class TelegramRetryAfter(Exception): retry_after = 1



import os
HERE = os.path.dirname(os.path.abspath(__file__))
dp = Dispatcher()
def owner(fn):
    """Katalog (Donatix mahsulotlari, o'yinlar, kurs, ustama) har doim platforma egasining bazasidan o'qiladi: mijozlar uni ko'radi, o'zgartira olmaydi."""
    import functools
    @functools.wraps(fn)
    def w(*a, **k):
        with TN.use(TN.OWNER): return fn(*a, **k)
    return w
def bot_of(t=None):
    """Mijozning Bot obyekti (birinchi chaqiruvda yaratiladi)."""
    t = t or TN.current()
    if t.bot is None: t.bot = Bot(C.BOT_TOKEN if t.id == 0 else t.token)
    return t.bot
class _BotProxy:
    """`bot` — joriy mijozning botiga yo'naltiruvchi proksi: eski kod `bot.send_message(...)` deb yozaveradi."""
    def __getattr__(self, n): return getattr(bot_of(), n)
bot = _BotProxy()

# Kod bo'laklarga ajratilgan. Hammasi bitta umumiy nomlar fazosida, shu tartibda yuklanadi (tartibni o'zgartirmang).
for _part in ("m_bot.py", "m_support.py", "m_commands.py", "m_api.py", "m_icons.py", "m_market.py", "m_admin.py", "m_server.py"):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), _part), encoding="utf-8") as _f:
        exec(compile(_f.read(), _part, "exec"), globals())

if __name__ == "__main__":
    asyncio.run(main())
