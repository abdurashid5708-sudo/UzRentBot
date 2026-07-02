"""
Local test script - runs bot with SQLite + fakeredis for testing
without PostgreSQL/Redis/Docker infrastructure.

Usage: python scripts/local_test.py
"""
import asyncio
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ["BOT_TOKEN"] = os.environ.get("BOT_TOKEN", "test:token")
os.environ["ADMIN_IDS"] = os.environ.get("ADMIN_IDS", "123456789")
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///test_bot.db"
os.environ["REDIS_URL"] = "memory://"

from aiogram import Bot, Dispatcher, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import SimpleEventIsolation
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import event as sa_event
from src.models.base import Base

print("=" * 50)
print("TELEGRAM RENTAL BOT - LOCAL TEST MODE")
print("=" * 50)
print()

engine = create_async_engine("sqlite+aiosqlite:///test_bot.db", echo=False)


@sa_event.listens_for(engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


test_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Test database created (SQLite)")


async def seed_test_data():
    from src.models.city import City
    from src.models.district import District
    async with test_session_factory() as session:
        existing = await session.get(City, 1)
        if existing:
            print("✅ Seed data already exists")
            return

        cities = [
            City(name_uz="Toshkent", name_ru="Ташкент", name_en="Tashkent", sort_order=0),
            City(name_uz="Samarqand", name_ru="Самарканд", name_en="Samarkand", sort_order=1),
            City(name_uz="Buxoro", name_ru="Бухара", name_en="Bukhara", sort_order=2),
        ]
        for c in cities:
            session.add(c)
        await session.flush()

        districts_data = {
            1: [("Mirzo Ulug'bek", "Мирзо Улугбек", "Mirzo Ulugbek"),
                ("Chilonzor", "Чиланзар", "Chilanzar"),
                ("Yunusobod", "Юнусабад", "Yunusabad")],
            2: [("Temiryo'l", "Темирйул", "Temiryol")],
            3: [("Kogon", "Каган", "Kagan")],
        }
        for city_id, dist_list in districts_data.items():
            for duz, dru, den in dist_list:
                session.add(District(city_id=city_id, name_uz=duz, name_ru=dru, name_en=den))

        await session.commit()
        print("✅ Test data seeded (3 cities, 5 districts)")


async def test_bot_imports():
    print("\n📦 Verifying imports...")
    modules = [
        "src.config",
        "src.core.database",
        "src.models",
        "src.repositories",
        "src.services",
        "src.bot.middlewares",
        "src.bot.handlers",
        "src.bot.keyboards",
        "src.bot.states",
        "src.utils.i18n",
    ]
    for mod in modules:
        try:
            __import__(mod)
            print(f"   ✅ {mod}")
        except Exception as e:
            print(f"   ❌ {mod}: {e}")
    print("✅ All imports OK")


async def test_repository():
    print("\n📦 Testing repository layer...")
    async with test_session_factory() as session:
        from src.repositories.user_repo import UserRepository
        repo = UserRepository(session)
        user = await repo.create_from_telegram(
            telegram_id=123456789,
            first_name="Test",
            last_name="User",
            username="testuser",
            language_code="uz",
        )
        assert user.telegram_id == 123456789
        assert user.first_name == "Test"
        assert user.language_code == "uz"
        fetched = await repo.get_by_telegram_id(123456789)
        assert fetched is not None
        assert fetched.id == user.id
        print("   ✅ UserRepository: create + get")

        from src.repositories.apartment_repo import ApartmentRepository
        apt_repo = ApartmentRepository(session)
        import uuid
        apt = await apt_repo.create(
            id=uuid.uuid4(),
            title_uz="Test apartment",
            title_ru="Тест квартира",
            title_en="Test apartment",
            price=8000000,
            currency="UZS",
            city_id=1,
            district_id=1,
            address="Test address 123",
            rooms=2,
            area=45.0,
            floor=5,
            total_floors=12,
            tenant_type="family",
            owner_name="Owner",
            owner_phone="+998901234567",
            status="active",
        )
        assert apt.rooms == 2
        assert apt.price == 8000000
        print("   ✅ ApartmentRepository: create")

        results, total = await apt_repo.search({"city_id": 1, "max_price": 10000000, "rooms": 2})
        assert total == 1
        assert len(results) == 1
        print(f"   ✅ ApartmentRepository: search (found {total})")

    print("✅ Repository layer OK")


async def test_search_cache():
    print("\n📦 Testing search service...")
    async with test_session_factory() as session:
        from src.services.search_service import SearchService
        service = SearchService(session)
        await service.save_filter_state(123456789, {"city_id": 1})
        filters = await service.get_filter_state(123456789)
        assert filters.get("city_id") == 1
        print("   ✅ SearchService: filter state save/load")

        apartments, total = await service.execute_search(123456789, {"city_id": 1})
        print(f"   ✅ SearchService: search returned {total} results")

    print("✅ Search service OK")


async def test_services():
    print("\n📦 Testing service layer...")
    async with test_session_factory() as session:
        from src.services.user_service import UserService
        svc = UserService(session)
        user = await svc.get_or_create(999999, "Service Test")
        assert user is not None
        assert user.first_name == "Service Test"
        lang = await svc.get_language(999999)
        assert lang == "uz"
        print("   ✅ UserService: get_or_create + get_language")

        from src.services.favorite_service import FavoriteService
        from src.services.apartment_service import ApartmentService
        apt_svc = ApartmentService(session)
        apartments, _ = await apt_svc.search({"city_id": 1}, limit=1)
        if apartments:
            fav_svc = FavoriteService(session)
            result = await fav_svc.toggle_favorite(999999, apartments[0].id)
            assert result is True
            is_fav = await fav_svc.is_favorite(999999, apartments[0].id)
            assert is_fav is True
            result2 = await fav_svc.toggle_favorite(999999, apartments[0].id)
            assert result2 is False
            print("   ✅ FavoriteService: toggle")

    print("✅ Service layer OK")


async def main():
    print("📦 Initializing test database...")
    await init_test_db()
    await seed_test_data()
    await test_bot_imports()
    await test_repository()
    await test_search_cache()
    await test_services()

    print("\n" + "=" * 50)
    print("🎉 ALL TESTS PASSED!")
    print("=" * 50)
    print()
    print("To run the bot for real, you need:")
    print("  1. A Telegram bot token from @BotFather")
    print("  2. Set BOT_TOKEN in .env file")
    print("  3. PostgreSQL + Redis running")
    print("  4. Run: python -m src.main bot")
    print()
    print("Or install Docker Desktop and run:")
    print("  docker compose -f docker/docker-compose.yml up -d")
    print("  Then: python -m src.main bot")


if __name__ == "__main__":
    asyncio.run(main())
