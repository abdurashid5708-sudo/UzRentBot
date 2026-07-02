import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.base import BaseRepository
from src.models.notification import Notification


class NotificationService:
    def __init__(self, session: AsyncSession):
        self.repo = BaseRepository(session, Notification)

    async def create_notification(
        self,
        user_id: int,
        type: str,
        title_uz: str,
        title_ru: str,
        title_en: str,
        body_uz: str | None = None,
        body_ru: str | None = None,
        body_en: str | None = None,
        data: dict | None = None,
    ) -> Notification:
        return await self.repo.create(
            user_id=user_id,
            type=type,
            title_uz=title_uz,
            title_ru=title_ru,
            title_en=title_en,
            body_uz=body_uz,
            body_ru=body_ru,
            body_en=body_en,
            data=data,
        )

    async def get_user_notifications(
        self, user_id: int, limit: int = 20
    ) -> list[Notification]:
        return await self.repo.get_many(user_id=user_id, limit=limit)

    async def get_unread_count(self, user_id: int) -> int:
        return await self.repo.count(user_id=user_id, is_read=False)

    async def mark_as_read(self, notification_id: uuid.UUID) -> None:
        await self.repo.update(
            filters={"id": notification_id},
            update_data={"is_read": True},
        )

    async def mark_all_as_read(self, user_id: int) -> None:
        notifications = await self.repo.get_many(
            user_id=user_id, is_read=False, limit=1000
        )
        for notif in notifications:
            notif.is_read = True
        if notifications:
            await self.repo.session.commit()
