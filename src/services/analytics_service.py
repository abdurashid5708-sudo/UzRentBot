from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.user_repo import UserRepository
from src.repositories.apartment_repo import ApartmentRepository
from src.repositories.search_repo import SearchRepository
from src.repositories.favorite_repo import FavoriteRepository


class AnalyticsService:
    def __init__(self, session: AsyncSession):
        self.user_repo = UserRepository(session)
        self.apartment_repo = ApartmentRepository(session)
        self.search_repo = SearchRepository(session)
        self.favorite_repo = FavoriteRepository(session)

    async def get_dashboard_stats(self) -> dict:
        apartment_stats = await self.apartment_repo.get_stats()
        user_count = await self.user_repo.count_active_users()
        return {
            **apartment_stats,
            "total_users": user_count,
        }

    async def get_daily_stats(self, days: int = 7) -> dict:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        return {
            "new_users": 0,
            "searches": 0,
            "views": 0,
        }
