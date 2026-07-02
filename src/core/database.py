import os
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
    AsyncEngine,
)
from sqlalchemy.pool import NullPool
from sqlalchemy import event as sa_event
from src.config import settings


engine: AsyncEngine | None = None
async_session_factory: async_sessionmaker[AsyncSession] | None = None


def _is_sqlite(url: str) -> bool:
    return url.startswith("sqlite")


def create_engine() -> AsyncEngine:
    if _is_sqlite(settings.database_url):
        eng = create_async_engine(
            settings.database_url,
            echo=False,
        )
        _enable_sqlite_pragmas(eng)
        return eng

    return create_async_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
        echo=False,
    )


def _enable_sqlite_pragmas(eng: AsyncEngine) -> None:
    @sa_event.listens_for(eng.sync_engine, "connect")
    def _set_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_session_factory(eng: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        eng,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def init_db() -> None:
    global engine, async_session_factory
    if engine is None:
        engine = create_engine()
        async_session_factory = create_session_factory(engine)
        
        # Auto-create tables for SQLite
        if _is_sqlite(settings.database_url):
            from src.models.base import Base
            # Import all models to ensure they are registered with Base.metadata
            from src.models import (
                apartment, user, city, district, complex, photo, favorite, 
                notification, promotion, report, saved_search, search_history, 
                broadcast, admin_log, api_key, feedback, language_string
            )
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    global engine
    if engine:
        await engine.dispose()
        engine = None


async def get_session() -> AsyncSession:
    if async_session_factory is None:
        await init_db()
    session = async_session_factory()
    try:
        yield session
    finally:
        await session.close()


def get_session_sync() -> async_sessionmaker[AsyncSession]:
    if async_session_factory is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    return async_session_factory
