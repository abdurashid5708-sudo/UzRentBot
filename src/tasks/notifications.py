import asyncio
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.celery_app import celery_app
from src.core.database import create_engine, create_session_factory
from src.models.notification import Notification
from src.models.saved_search import SavedSearch
from src.models.apartment import Apartment
from src.models.user import User


def _get_session() -> AsyncSession:
    engine = create_engine()
    factory = create_session_factory(engine)
    return factory()


def _apartment_matches_search(apartment: Apartment, filters: dict) -> bool:
    if not filters:
        return True
    if filters.get("city_id") and apartment.city_id != filters["city_id"]:
        return False
    if filters.get("district_id") and apartment.district_id != filters["district_id"]:
        return False
    if filters.get("min_price") and apartment.price < filters["min_price"]:
        return False
    if filters.get("max_price") and apartment.price > filters["max_price"]:
        return False
    if filters.get("rooms") and apartment.rooms != int(filters["rooms"]):
        return False
    if filters.get("tenant_type") and apartment.tenant_type != filters["tenant_type"]:
        return False
    return True


async def check_saved_searches_async(apartment_id: str):
    session = _get_session()
    try:
        result = await session.execute(
            select(SavedSearch).where(SavedSearch.notify_on_new == True)
        )
        saved_searches = result.scalars().all()

        result = await session.execute(
            select(Apartment).where(Apartment.id == uuid.UUID(apartment_id))
        )
        apartment = result.scalar_one_or_none()
        if not apartment:
            return {"matched": 0}

        matched = 0
        for ss in saved_searches:
            if not _apartment_matches_search(apartment, ss.filters):
                continue
            notif = Notification(
                user_id=ss.user_id,
                type="new_apartment",
                title_uz="Yangi kvartira topildi!",
                title_ru="Найдена новая квартира!",
                title_en="New apartment found!",
                body_uz=f"'{ss.name}' qidiruvingiz bo'yicha yangi kvartira: {apartment.title_uz}",
                body_ru=f"Новая квартира по вашему поиску '{ss.name}': {apartment.title_ru}",
                body_en=f"New apartment matching '{ss.name}': {apartment.title_en}",
                data={"apartment_id": str(apartment.id), "search_id": str(ss.id)},
            )
            session.add(notif)
            ss.last_notified_at = datetime.now(timezone.utc)
            matched += 1
        await session.commit()
        
        # In a native setup, trigger the notification sender immediately
        if matched > 0:
            result = await session.execute(
                select(Notification).where(Notification.is_read == False)
            )
            notifications = result.scalars().all()
            for n in notifications:
                asyncio.create_task(send_notification_async(str(n.id)))

        return {"matched": matched}
    except Exception as e:
        await session.rollback()
        raise e
    finally:
        await session.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def check_saved_searches(self, apartment_id: str):
    return asyncio.run(check_saved_searches_async(apartment_id))


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
async def send_notification_async(notification_id: str):
    session = _get_session()
    try:
        result = await session.execute(
            select(Notification).where(Notification.id == uuid.UUID(notification_id))
        )
        notif = result.scalar_one_or_none()
        if not notif or notif.is_read:
            return {"sent": False, "reason": "not_found_or_read"}

        result = await session.execute(
            select(User).where(User.telegram_id == notif.user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return {"sent": False, "reason": "user_not_found"}

        lang = user.language_code or "uz"
        title = getattr(notif, f"title_{lang}", notif.title_uz)
        body = getattr(notif, f"body_{lang}", notif.body_uz) or ""

        text = f"🔔 *{title}*\n\n{body}" if body else f"🔔 *{title}*"

        from src.config import settings
        from aiogram import Bot
        from aiogram.client.default import DefaultBotProperties
        from aiogram.enums import ParseMode

        bot = Bot(
            token=settings.bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        try:
            msg = await bot.send_message(chat_id=notif.user_id, text=text, parse_mode="Markdown")
            notif.telegram_message_id = msg.message_id
            await session.commit()
            await bot.session.close()
            return {"sent": True}
        except Exception as e:
            await bot.session.close()
            raise e
    except Exception as e:
        await session.rollback()
        raise e
    finally:
        await session.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_notification(self, notification_id: str):
    return asyncio.run(send_notification_async(notification_id))
