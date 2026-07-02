from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.user_repo import UserRepository
from src.models.user import User


class UserService:
    def __init__(self, session: AsyncSession):
        self.repo = UserRepository(session)

    async def get_or_create(
        self,
        telegram_id: int,
        first_name: str,
        last_name: str | None = None,
        username: str | None = None,
        language_code: str = "uz",
    ) -> User:
        user = await self.repo.get_by_telegram_id(telegram_id)
        if user:
            if user.username != username or user.first_name != first_name or user.last_name != last_name:
                await self.repo.update(
                    filters={"telegram_id": telegram_id},
                    update_data={
                        "username": username,
                        "first_name": first_name,
                        "last_name": last_name,
                        "last_activity_at": datetime.now(timezone.utc),
                    },
                )
            return user
        return await self.repo.create_from_telegram(
            telegram_id=telegram_id,
            first_name=first_name,
            last_name=last_name,
            username=username,
            language_code=language_code,
        )

    async def set_language(self, telegram_id: int, language_code: str) -> User | None:
        return await self.repo.update_language(telegram_id, language_code)

    async def get_language(self, telegram_id: int) -> str:
        user = await self.repo.get_by_telegram_id(telegram_id)
        return user.language_code if user else "uz"

    async def set_admin(self, telegram_id: int, is_admin: bool = True) -> User | None:
        return await self.repo.set_admin(telegram_id, is_admin)

    async def is_admin(self, telegram_id: int) -> bool:
        user = await self.repo.get_by_telegram_id(telegram_id)
        return user.is_admin if user else False

    async def get_user(self, telegram_id: int) -> User | None:
        return await self.repo.get_by_telegram_id(telegram_id)

    async def block_user(self, telegram_id: int) -> User | None:
        return await self.repo.update(
            filters={"telegram_id": telegram_id},
            update_data={"is_blocked": True},
        )

    async def unblock_user(self, telegram_id: int) -> User | None:
        return await self.repo.update(
            filters={"telegram_id": telegram_id},
            update_data={"is_blocked": False},
        )

    async def get_active_users_count(self) -> int:
        return await self.repo.count_active_users()
