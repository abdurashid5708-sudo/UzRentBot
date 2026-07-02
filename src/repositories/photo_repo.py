import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.photo import ApartmentPhoto
from src.repositories.base import BaseRepository


class PhotoRepository(BaseRepository[ApartmentPhoto]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ApartmentPhoto)

    async def get_by_apartment(self, apartment_id: uuid.UUID) -> list[ApartmentPhoto]:
        query = (
            select(ApartmentPhoto)
            .where(ApartmentPhoto.apartment_id == apartment_id)
            .order_by(ApartmentPhoto.sort_order)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_main_photo(self, apartment_id: uuid.UUID) -> ApartmentPhoto | None:
        query = (
            select(ApartmentPhoto)
            .where(
                ApartmentPhoto.apartment_id == apartment_id,
                ApartmentPhoto.is_main == True,
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def delete_by_apartment(self, apartment_id: uuid.UUID) -> None:
        photos = await self.get_by_apartment(apartment_id)
        for photo in photos:
            await self.session.delete(photo)
        await self.session.commit()

    async def set_main_photo(self, photo_id: uuid.UUID, apartment_id: uuid.UUID) -> None:
        await self.session.execute(
            select(ApartmentPhoto).where(
                ApartmentPhoto.apartment_id == apartment_id,
                ApartmentPhoto.is_main == True,
            )
        )
        await self.update(
            filters={"id": photo_id},
            update_data={"is_main": True},
        )
        other_photos = await self.get_by_apartment(apartment_id)
        for photo in other_photos:
            if photo.id != photo_id and photo.is_main:
                photo.is_main = False
        await self.session.commit()

    async def count_by_apartment(self, apartment_id: uuid.UUID) -> int:
        return len(await self.get_by_apartment(apartment_id))
