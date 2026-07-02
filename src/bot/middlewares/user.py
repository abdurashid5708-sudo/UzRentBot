from typing import Callable, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TelegramUser
from src.core.database import get_session
from src.services.user_service import UserService


class UserRegisterMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TelegramUser | None = data.get("event_from_user")
        if tg_user and not tg_user.is_bot:
            async for session in get_session():
                user_service = UserService(session)
                user = await user_service.get_or_create(
                    telegram_id=tg_user.id,
                    first_name=tg_user.first_name or "",
                    last_name=tg_user.last_name,
                    username=tg_user.username,
                    language_code=tg_user.language_code or "uz",
                )
                data["user"] = user
                data["db_session"] = session
                break
        return await handler(event, data)
