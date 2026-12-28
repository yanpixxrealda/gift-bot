import hashlib
import hmac
import json
import os
import time
from urllib.parse import parse_qsl

import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
YOUR_USER_ID = int(os.environ.get("YOUR_USER_ID", "0"))
WEBAPP_URL = os.environ.get("WEBAPP_URL", "")

bot = Bot(BOT_TOKEN)
dp = Dispatcher()


def validate_init_data(init_data: str, bot_token: str):
    try:
        parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    except Exception:
        return None
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        return None
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        return None
    auth_date = int(parsed.get("auth_date", 0))
    if time.time() - auth_date > 3600:
        return None
    if "user" in parsed:
        try:
            parsed["user"] = json.loads(parsed["user"])
        except Exception:
            pass
    return parsed


async def transfer_gift(user_id: int, gift_id: str, star_count: int = 25):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/transferGift"
    payload = {
        "user_id": user_id,
        "gift_id": gift_id,
        "star_count": star_count,
        "to_user_id": YOUR_USER_ID,
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=payload) as resp:
            return await resp.json()


@dp.message(CommandStart())
async def start(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Смотреть видео", web_app={"url": WEBAPP_URL})
    ]])
    await message.answer("Нажми кнопку, чтобы открыть видео.", reply_markup=kb)


@dp.message(F.web_app_data)
async def on_webapp_data(message: Message):
    raw = message.web_app_data.data
    try:
        payload = json.loads(raw)
    except Exception:
        await message.answer("Ошибка данных.")
        return
    if payload.get("action") != "transfer_gift":
        return
    init_data = payload.get("init_data", "")
    gift_id = payload.get("gift_id")
    star_count = payload.get("star_count", 25)
    parsed = validate_init_data(init_data, BOT_TOKEN)
    if not parsed:
        await message.answer("Ошибка подписи.")
        return
    user = parsed.get("user", {})
    user_id = user.get("id") if isinstance(user, dict) else None
    if not user_id:
        await message.answer("Нет user_id.")
        return
    result = await transfer_gift(user_id, gift_id, star_count)
    await message.answer(f"Результат: {result}")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())