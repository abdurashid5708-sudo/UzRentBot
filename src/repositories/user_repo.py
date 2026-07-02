from sqlalchemy import select, BigInteger
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.user import User
from src.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, User)

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        return await self.get(telegram_id=telegram_id)

    async def create_from_telegram(
        self,
        telegram_id: int,
        first_name: str,
        last_name: str | None = None,
        username: str | None = None,
        language_code: str = "uz",
    ) -> User:
        return await self.create(
            telegram_id=telegram_id,
            first_name=first_name,
            last_name=last_name,
            username=username,
            language_code=language_code,
        )

    async def update_language(self, telegram_id: int, language_code: str) -> User | None:
        return await self.update(
            filters={"telegram_id": telegram_id},
            update_data={"language_code": language_code},
        )

    async def set_admin(self, telegram_id: int, is_admin: bool = True) -> User | None:
        return await self.update(
            filters={"telegram_id": telegram_id},
            update_data={"is_admin": is_admin},
        )

    async def get_active_admins(self) -> list[User]:
        query = select(User).where(
            User.is_admin == True,
            User.is_active == True,
            User.is_blocked == False,
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_all_active_users(self) -> list[User]:
        query = select(User).where(User.is_active == True, User.is_blocked == False)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_active_users(self) -> int:
        return await self.count(is_active=True, is_blocked=False)

    async def search_by_username(self, query: str, limit: int = 20) -> list[User]:
        stmt = (
            select(User)
            .where(User.username.ilike(f"%{query}%"))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
