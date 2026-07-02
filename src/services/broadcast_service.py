from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.base import BaseRepository
from src.models.broadcast import Broadcast


class BroadcastService:
    def __init__(self, session: AsyncSession):
        self.repo = BaseRepository(session, Broadcast)

    async def create_broadcast(
        self,
        admin_id: int,
        message_uz: str,
        message_ru: str,
        message_en: str,
        target_filter: dict | None = None,
        scheduled_for: datetime | None = None,
    ) -> Broadcast:
        return await self.repo.create(
            admin_id=admin_id,
            message_uz=message_uz,
            message_ru=message_ru,
            message_en=message_en,
            target_filter=target_filter,
            scheduled_for=scheduled_for,
        )

    async def get_pending_broadcasts(self) -> list[Broadcast]:
        return await self.repo.get_many(status="draft", limit=50)
