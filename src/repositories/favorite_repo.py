import uuid
from datetime import datetime, timezone
from sqlalchemy import select, delete, desc
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.favorite import Favorite
from src.models.apartment import Apartment
from src.repositories.base import BaseRepository


class FavoriteRepository(BaseRepository[Favorite]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Favorite)

    async def add_favorite(self, user_id: int, apartment_id: uuid.UUID) -> Favorite | None:
        existing = await self.get(user_id=user_id, apartment_id=apartment_id)
        if existing:
            return existing
        return await self.create(user_id=user_id, apartment_id=apartment_id)

    async def remove_favorite(self, user_id: int, apartment_id: uuid.UUID) -> bool:
        fav = await self.get(user_id=user_id, apartment_id=apartment_id)
        if fav:
            await self.session.delete(fav)
            await self.session.commit()
            return True
        return False

    async def get_user_favorites(self, user_id: int, limit: int = 50, offset: int = 0) -> list[Apartment]:
        query = (
            select(Apartment)
            .join(Favorite, Favorite.apartment_id == Apartment.id)
            .where(Favorite.user_id == user_id)
            .order_by(desc(Favorite.created_at))
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def is_favorite(self, user_id: int, apartment_id: uuid.UUID) -> bool:
        fav = await self.get(user_id=user_id, apartment_id=apartment_id)
        return fav is not None

    async def count_user_favorites(self, user_id: int) -> int:
        return await self.count(user_id=user_id)
