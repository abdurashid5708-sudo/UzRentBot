from datetime import datetime, timezone
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.search_history import SearchHistory
from src.repositories.base import BaseRepository


class SearchRepository(BaseRepository[SearchHistory]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, SearchHistory)

    async def record_search(
        self, user_id: int, filters: dict, results_count: int
    ) -> SearchHistory:
        return await self.create(
            user_id=user_id,
            filters=filters,
            results_count=results_count,
        )

    async def get_user_history(
        self, user_id: int, limit: int = 20
    ) -> list[SearchHistory]:
        query = (
            select(SearchHistory)
            .where(SearchHistory.user_id == user_id)
            .order_by(desc(SearchHistory.created_at))
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_popular_searches(
        self, since: datetime | None = None, limit: int = 20
    ) -> list[tuple]:
        filters_field = SearchHistory.filters
        query = (
            select(filters_field, func.count(filters_field).label("count"))
            .select_from(SearchHistory)
            .group_by(filters_field)
            .order_by(desc("count"))
            .limit(limit)
        )
        if since:
            query = query.where(SearchHistory.created_at >= since)
        result = await self.session.execute(query)
        return list(result.all())
