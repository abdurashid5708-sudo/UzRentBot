import uuid
from datetime import datetime, timezone
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.apartment_repo import ApartmentRepository
from src.repositories.photo_repo import PhotoRepository
from src.models.apartment import Apartment
from src.models.photo import ApartmentPhoto


class ApartmentService:
    def __init__(self, session: AsyncSession):
        self.repo = ApartmentRepository(session)
        self.photo_repo = PhotoRepository(session)

    async def create_apartment(self, data: dict[str, Any]) -> Apartment:
        data["published_at"] = datetime.now(timezone.utc)
        return await self.repo.create(**data)

    async def update_apartment(self, apartment_id: uuid.UUID, data: dict[str, Any]) -> Apartment | None:
        return await self.repo.update(
            filters={"id": apartment_id},
            update_data=data,
        )

    async def delete_apartment(self, apartment_id: uuid.UUID) -> bool:
        return await self.repo.delete(id=apartment_id)

    async def get_apartment(self, apartment_id: uuid.UUID) -> Apartment | None:
        return await self.repo.get_by_id(apartment_id)

    async def change_status(self, apartment_id: uuid.UUID, status: str) -> Apartment | None:
        return await self.repo.update(
            filters={"id": apartment_id},
            update_data={"status": status},
        )

    async def search(
        self,
        filters: dict[str, Any],
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Apartment], int]:
        return await self.repo.search(filters, offset, limit)

    async def add_photo(
        self,
        apartment_id: uuid.UUID,
        telegram_file_id: str,
        telegram_file_unique_id: str,
        file_size: int | None = None,
        width: int | None = None,
        height: int | None = None,
        sort_order: int = 0,
    ) -> ApartmentPhoto:
        photo_count = await self.photo_repo.count_by_apartment(apartment_id)
        return await self.photo_repo.create(
            apartment_id=apartment_id,
            telegram_file_id=telegram_file_id,
            telegram_file_unique_id=telegram_file_unique_id,
            file_size=file_size,
            width=width,
            height=height,
            sort_order=sort_order,
            is_main=(photo_count == 0),
        )

    async def get_photos(self, apartment_id: uuid.UUID) -> list[ApartmentPhoto]:
        return await self.photo_repo.get_by_apartment(apartment_id)

    async def get_stats(self) -> dict:
        return await self.repo.get_stats()

    async def increment_views(self, apartment_id: uuid.UUID) -> None:
        await self.repo.increment_views(apartment_id)

    async def get_premium_listings(self, limit: int = 10) -> list[Apartment]:
        return await self.repo.get_premium_active(limit)
