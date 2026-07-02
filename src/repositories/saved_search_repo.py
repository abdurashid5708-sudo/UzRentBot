import uuid
from typing import List
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.saved_search import SavedSearch


class SavedSearchRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_id: int, name: str, filters: dict) -> SavedSearch:
        saved_search = SavedSearch(
            user_id=user_id,
            name=name,
            filters=filters,
            notify_on_new=True
        )
        self.session.add(saved_search)
        await self.session.commit()
        await self.session.refresh(saved_search)
        return saved_search

    async def get_by_user(self, user_id: int) -> List[SavedSearch]:
        query = select(SavedSearch).where(SavedSearch.user_id == user_id).order_by(SavedSearch.created_at.desc())
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_all_active(self) -> List[SavedSearch]:
        query = select(SavedSearch).where(SavedSearch.notify_on_new == True)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def delete(self, search_id: uuid.UUID, user_id: int) -> bool:
        query = delete(SavedSearch).where(
            SavedSearch.id == search_id,
            SavedSearch.user_id == user_id
        )
        result = await self.session.execute(query)
        await self.session.commit()
        return result.rowcount > 0
