from typing import Callable, Any, Awaitable
import time
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TelegramUser

# Simple in-memory throttle cache: {user_id: [timestamp1, timestamp2, ...]}
_throttle_cache: dict[int, list[float]] = {}


class ThrottleMiddleware(BaseMiddleware):
    def __init__(self, rate: int = 10, per: int = 60):
        self.rate = rate
        self.per = per

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TelegramUser | None = data.get("event_from_user")
        if tg_user:
            user_id = tg_user.id
            now = time.time()
            window_start = now - self.per
            
            # Get or create user history
            if user_id not in _throttle_cache:
                _throttle_cache[user_id] = []
                
            # Filter timestamps to only those within the window
            history = _throttle_cache[user_id]
            history = [ts for ts in history if ts > window_start]
            
            if len(history) >= self.rate:
                from aiogram.types import CallbackQuery, Message
                if isinstance(event, Message):
                    await event.answer("⏳ So'rovlar soni cheklangan. Birozdan keyin qayta urinib ko'ring.")
                elif isinstance(event, CallbackQuery):
                    await event.answer("⏳ So'rovlar soni cheklangan.", show_alert=True)
                return
                
            history.append(now)
            _throttle_cache[user_id] = history
            
        return await handler(event, data)
