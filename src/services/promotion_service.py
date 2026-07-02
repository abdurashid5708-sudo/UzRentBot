import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.base import BaseRepository
from src.models.promotion import PaidPromotion
from src.repositories.apartment_repo import ApartmentRepository


class PromotionService:
    def __init__(self, session: AsyncSession):
        self.repo = BaseRepository(session, PaidPromotion)
        self.apartment_repo = ApartmentRepository(session)

    async def create_promotion(
        self,
        apartment_id: uuid.UUID,
        promo_type: str = "premium",
        duration_days: int = 30,
        amount: float = 0,
        currency: str = "UZS",
    ) -> PaidPromotion:
        now = datetime.now(timezone.utc)
        end = now + timedelta(days=duration_days)
        promo = await self.repo.create(
            apartment_id=apartment_id,
            type=promo_type,
            start_date=now,
            end_date=end,
            amount=amount,
            currency=currency,
            payment_status="completed",
        )
        await self.apartment_repo.update(
            filters={"id": apartment_id},
            update_data={"is_premium": True},
        )
        return promo

    async def expire_promotions(self) -> int:
        now = datetime.now(timezone.utc)
        expired = await self.repo.get_many(end_date=now, limit=100)
        count = 0
        for promo in expired:
            await self.apartment_repo.update(
                filters={"id": promo.apartment_id},
                update_data={"is_premium": False},
            )
            count += 1
        return count

    async def get_active_promotions(self, limit: int = 20) -> list[PaidPromotion]:
        from sqlalchemy import select
        stmt = (
            select(PaidPromotion)
            .where(PaidPromotion.end_date > datetime.now(timezone.utc))
            .order_by(PaidPromotion.created_at.desc())
            .limit(limit)
        )
        result = await self.repo.session.execute(stmt)
        return list(result.scalars().all())

    async def cancel_promotion(self, promo_id: uuid.UUID) -> bool:
        promo = await self.repo.get(id=promo_id)
        if not promo:
            return False
        await self.apartment_repo.update(
            filters={"id": promo.apartment_id},
            update_data={"is_premium": False},
        )
        await self.repo.delete(id=promo_id)
        return True
