import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.favorite_repo import FavoriteRepository
from src.models.apartment import Apartment


class FavoriteService:
    def __init__(self, session: AsyncSession):
        self.repo = FavoriteRepository(session)

    async def toggle_favorite(self, user_id: int, apartment_id: uuid.UUID) -> bool:
        is_fav = await self.repo.is_favorite(user_id, apartment_id)
        if is_fav:
            await self.repo.remove_favorite(user_id, apartment_id)
            return False
        await self.repo.add_favorite(user_id, apartment_id)
        return True

    async def add_favorite(self, user_id: int, apartment_id: uuid.UUID) -> bool:
        existing = await self.repo.is_favorite(user_id, apartment_id)
        if not existing:
            await self.repo.add_favorite(user_id, apartment_id)
            return True
        return False

    async def remove_favorite(self, user_id: int, apartment_id: uuid.UUID) -> bool:
        return await self.repo.remove_favorite(user_id, apartment_id)

    async def get_user_favorites(
        self, user_id: int, limit: int = 50, offset: int = 0
    ) -> list[Apartment]:
        return await self.repo.get_user_favorites(user_id, limit, offset)

    async def is_favorite(self, user_id: int, apartment_id: uuid.UUID) -> bool:
        return await self.repo.is_favorite(user_id, apartment_id)

    async def count_user_favorites(self, user_id: int) -> int:
        return await self.repo.count_user_favorites(user_id)
