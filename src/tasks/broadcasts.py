import asyncio
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.celery_app import celery_app
from src.core.database import create_engine, create_session_factory
from src.models.broadcast import Broadcast
from src.models.user import User


def _get_session() -> AsyncSession:
    engine = create_engine()
    factory = create_session_factory(engine)
    return factory()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_broadcast(self, broadcast_id: str):
    async def _run():
        session = _get_session()
        try:
            result = await session.execute(
                select(Broadcast).where(Broadcast.id == uuid.UUID(broadcast_id))
            )
            broadcast = result.scalar_one_or_none()
            if not broadcast:
                return {"sent": 0, "failed": 0, "reason": "not_found"}

            result = await session.execute(
                select(User).where(User.is_active == True, User.is_blocked == False)
            )
            users = result.scalars().all()

            from src.config import settings
            from aiogram import Bot
            from aiogram.client.default import DefaultBotProperties
            from aiogram.enums import ParseMode

            bot = Bot(
                token=settings.bot_token,
                default=DefaultBotProperties(parse_mode=ParseMode.HTML),
            )

            sent = 0
            failed = 0
            broadcast.status = "sending"
            broadcast.total_count = len(users)
            await session.commit()

            for user in users:
                try:
                    lang = user.language_code or "uz"
                    text = getattr(broadcast, f"message_{lang}", broadcast.message_uz)
                    await bot.send_message(chat_id=user.telegram_id, text=text, parse_mode="Markdown")
                    sent += 1
                except Exception:
                    failed += 1
                broadcast.sent_count = sent
                broadcast.failed_count = failed
                await session.commit()

            broadcast.status = "completed"
            broadcast.completed_at = datetime.now(timezone.utc)
            await session.commit()
            await bot.session.close()
            return {"sent": sent, "failed": failed}
        except Exception as e:
            await session.rollback()
            broadcast.status = "failed"
            await session.commit()
            raise self.retry(exc=e)
        finally:
            await session.close()

    return asyncio.run(_run())


@celery_app.task(bind=True)
def send_pending_broadcasts(self):
    async def _run():
        session = _get_session()
        try:
            result = await session.execute(
                select(Broadcast).where(Broadcast.status == "draft")
            )
            broadcasts = result.scalars().all()
            for bc in broadcasts:
                process_broadcast.delay(str(bc.id))
            return {"dispatched": len(broadcasts)}
        finally:
            await session.close()

    return asyncio.run(_run())
