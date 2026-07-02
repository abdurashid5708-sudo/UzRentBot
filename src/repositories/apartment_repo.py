import uuid
from typing import Any
from sqlalchemy import select, func, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.apartment import Apartment
from src.repositories.base import BaseRepository


class ApartmentRepository(BaseRepository[Apartment]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Apartment)

    async def get_by_id(self, apartment_id: uuid.UUID) -> Apartment | None:
        return await self.get(id=apartment_id)

    async def search(
        self,
        filters: dict[str, Any],
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Apartment], int]:
        status_filter = filters.get("status", "active")
        conditions = [Apartment.status == status_filter]

        if city_id := filters.get("city_id"):
            conditions.append(Apartment.city_id == city_id)

        if district_id := filters.get("district_id"):
            conditions.append(Apartment.district_id == district_id)

        if complex_id := filters.get("complex_id"):
            conditions.append(Apartment.complex_id == complex_id)

        if min_price := filters.get("min_price"):
            conditions.append(Apartment.price >= min_price)

        if max_price := filters.get("max_price"):
            conditions.append(Apartment.price <= max_price)

        if rooms := filters.get("rooms"):
            conditions.append(Apartment.rooms == rooms)

        if min_area := filters.get("min_area"):
            conditions.append(Apartment.area >= min_area)

        if max_area := filters.get("max_area"):
            conditions.append(Apartment.area <= max_area)

        if floor := filters.get("floor"):
            conditions.append(Apartment.floor == floor)

        if tenant_type := filters.get("tenant_type"):
            conditions.append(Apartment.tenant_type == tenant_type)

        if filters.get("smoking_allowed") is not None:
            conditions.append(Apartment.smoking_allowed == filters["smoking_allowed"])

        if filters.get("pets_allowed") is not None:
            conditions.append(Apartment.pets_allowed == filters["pets_allowed"])

        if filters.get("has_elevator") is not None:
            conditions.append(Apartment.has_elevator == filters["has_elevator"])

        if filters.get("has_air_conditioner") is not None:
            conditions.append(Apartment.has_air_conditioner == filters["has_air_conditioner"])

        if filters.get("has_parking") is not None:
            conditions.append(Apartment.has_parking == filters["has_parking"])

        if filters.get("has_wifi") is not None:
            conditions.append(Apartment.has_wifi == filters["has_wifi"])

        if filters.get("is_furnished") is not None:
            conditions.append(Apartment.is_furnished == filters["is_furnished"])

        if filters.get("is_premium") is not None:
            conditions.append(Apartment.is_premium == filters["is_premium"])

        if filters.get("is_verified") is not None:
            conditions.append(Apartment.is_verified == filters["is_verified"])

        if text_query := filters.get("text"):
            ts_query = func.plainto_tsquery("simple", text_query)
            conditions.append(Apartment.search_vector.op("@@")(ts_query))

        sort = filters.get("sort", "newest")

        count_query = select(func.count()).select_from(Apartment).where(and_(*conditions))
        total = await self.session.scalar(count_query) or 0

        query = (
            select(Apartment)
            .where(and_(*conditions))
            .order_by(desc(Apartment.is_premium))
        )

        if sort == "price_asc":
            query = query.order_by(asc(Apartment.price))
        elif sort == "price_desc":
            query = query.order_by(desc(Apartment.price))
        elif sort == "area_asc":
            query = query.order_by(asc(Apartment.area))
        elif sort == "area_desc":
            query = query.order_by(desc(Apartment.area))
        elif sort == "oldest":
            query = query.order_by(asc(Apartment.published_at))
        else:
            query = query.order_by(desc(Apartment.published_at))

        query = query.offset(offset).limit(limit)
        result = await self.session.execute(query)
        apartments = list(result.scalars().all())

        return apartments, total

    async def get_by_city(self, city_id: int, status: str = "active", limit: int = 20) -> list[Apartment]:
        query = (
            select(Apartment)
            .where(Apartment.city_id == city_id, Apartment.status == status)
            .order_by(desc(Apartment.is_premium), desc(Apartment.published_at))
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_premium_active(self, limit: int = 10) -> list[Apartment]:
        query = (
            select(Apartment)
            .where(Apartment.is_premium == True, Apartment.status == "active")
            .order_by(desc(Apartment.published_at))
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def increment_views(self, apartment_id: uuid.UUID) -> None:
        from sqlalchemy import update
        await self.session.execute(
            update(Apartment)
            .where(Apartment.id == apartment_id)
            .values(views_count=Apartment.views_count + 1)
        )
        await self.session.commit()

    async def get_stats(self) -> dict:
        total = await self.count()
        active = await self.count(status="active")
        rented = await self.count(status="rented")
        reserved = await self.count(status="reserved")
        premium = await self.count(is_premium=True, status="active")
        verified = await self.count(is_verified=True, status="active")

        return {
            "total": total,
            "active": active,
            "rented": rented,
            "reserved": reserved,
            "premium": premium,
            "verified": verified,
        }
