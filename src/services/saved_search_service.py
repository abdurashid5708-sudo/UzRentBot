import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.saved_search_repo import SavedSearchRepository
from src.models.saved_search import SavedSearch


class SavedSearchService:
    def __init__(self, session: AsyncSession):
        self.repo = SavedSearchRepository(session)

    async def save_search(self, user_id: int, name: str, filters: dict) -> SavedSearch:
        # Clean up empty filters before saving
        clean_filters = {k: v for k, v in filters.items() if v}
        return await self.repo.create(user_id, name, clean_filters)

    async def get_user_saved_searches(self, user_id: int) -> List[SavedSearch]:
        return await self.repo.get_by_user(user_id)

    async def delete_saved_search(self, search_id: uuid.UUID, user_id: int) -> bool:
        return await self.repo.delete(search_id, user_id)
