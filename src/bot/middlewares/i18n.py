from typing import Callable, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TelegramUser
from src.utils.i18n import I18n


class I18nMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        lang = "uz"
        db_user = data.get("user")
        if db_user and hasattr(db_user, "language_code"):
            lang = db_user.language_code
        tg_user: TelegramUser | None = data.get("event_from_user")
        if tg_user:
            from src.core.redis import get_redis
            redis = await get_redis()
            cached_lang = await redis.get(f"user:lang:{tg_user.id}")
            if cached_lang:
                lang = cached_lang
        i18n = I18n.get(lang)
        data["i18n"] = i18n
        data["lang"] = lang
        data["get_text"] = i18n.get_text
        return await handler(event, data)
