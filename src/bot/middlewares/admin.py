from typing import Callable, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from src.config import ADMIN_IDS


class AdminMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = data.get("event_from_user")
        if tg_user and tg_user.id not in ADMIN_IDS:
            if isinstance(event, Message):
                await event.answer("🚫 Bu buyruq faqat adminlar uchun.")
            elif isinstance(event, CallbackQuery):
                await event.answer("🚫 Faqat adminlar uchun", show_alert=True)
            return
        return await handler(event, data)
