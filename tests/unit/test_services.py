import uuid
import pytest
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.city import City
from src.models.district import District
from src.models.apartment import Apartment
from src.services.user_service import UserService
from src.services.apartment_service import ApartmentService
from src.services.favorite_service import FavoriteService
from src.services.notification_service import NotificationService
from src.services.analytics_service import AnalyticsService


pytestmark = pytest.mark.asyncio


class TestUserService:
    async def test_get_or_create_new_user(self, session: AsyncSession):
        svc = UserService(session)
        user = await svc.get_or_create(
            telegram_id=99999,
            first_name="New",
            last_name="User",
            username="newuser",
            language_code="en",
        )
        assert user is not None
        assert user.telegram_id == 99999
        assert user.first_name == "New"
        assert user.language_code == "en"

    async def test_get_or_create_existing_user(self, session: AsyncSession):
        svc = UserService(session)
        user1 = await svc.get_or_create(telegram_id=88888, first_name="First")
        user2 = await svc.get_or_create(telegram_id=88888, first_name="First")
        assert user1.id == user2.id

    async def test_get_or_create_updates_username(self, session: AsyncSession):
        svc = UserService(session)
        await svc.get_or_create(telegram_id=77777, first_name="A", username="old")
        updated = await svc.get_or_create(telegram_id=77777, first_name="A", username="new")
        assert updated.username == "new"

    async def test_set_language(self, session: AsyncSession):
        svc = UserService(session)
        await svc.get_or_create(telegram_id=11111, first_name="A")
        result = await svc.set_language(11111, "ru")
        assert result is not None
        assert result.language_code == "ru"

    async def test_get_language(self, session: AsyncSession):
        svc = UserService(session)
        await svc.get_or_create(telegram_id=22222, first_name="A", language_code="en")
        lang = await svc.get_language(22222)
        assert lang == "en"

    async def test_get_language_default(self, session: AsyncSession):
        svc = UserService(session)
        lang = await svc.get_language(999999999)
        assert lang == "uz"

    async def test_is_admin(self, session: AsyncSession):
        svc = UserService(session)
        await svc.get_or_create(telegram_id=33333, first_name="A")
        assert await svc.is_admin(33333) is False
        from src.repositories.user_repo import UserRepository
        await UserRepository(session).set_admin(33333, True)
        assert await svc.is_admin(33333) is True

    async def test_block_unblock_user(self, session: AsyncSession):
        svc = UserService(session)
        await svc.get_or_create(telegram_id=44444, first_name="A")
        blocked = await svc.block_user(44444)
        assert blocked is not None
        assert blocked.is_blocked is True
        unblocked = await svc.unblock_user(44444)
        assert unblocked is not None
        assert unblocked.is_blocked is False

    async def test_get_active_users_count(self, session: AsyncSession):
        svc = UserService(session)
        for i in range(3):
            await svc.get_or_create(telegram_id=50000 + i, first_name=f"U{i}")
        count = await svc.get_active_users_count()
        assert count >= 3

    async def test_get_user(self, session: AsyncSession):
        svc = UserService(session)
        await svc.get_or_create(telegram_id=60000, first_name="Test")
        user = await svc.get_user(60000)
        assert user is not None
        assert user.first_name == "Test"
        assert await svc.get_user(99999) is None


class TestApartmentService:
    async def _setup(self, session: AsyncSession):
        session.add(City(id=1, name_uz="Toshkent", name_ru="Ташкент", name_en="Tashkent"))
        session.add(District(id=1, city_id=1, name_uz="Mirzo", name_ru="Мирзо", name_en="Mirzo"))
        await session.commit()

    async def test_create_apartment(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        apt = await svc.create_apartment({
            "title_uz": "Test", "title_ru": "Тест", "title_en": "Test",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "area": 45.0, "floor": 3, "total_floors": 9,
            "tenant_type": "family",
            "owner_name": "Owner", "owner_phone": "+998901234567",
            "status": "active",
        })
        assert apt.id is not None
        assert apt.rooms == 2
        assert apt.published_at is not None

    async def test_get_apartment(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        apt = await svc.create_apartment({
            "title_uz": "GetTest", "title_ru": "Get", "title_en": "Get",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "tenant_type": "family",
            "owner_name": "O", "owner_phone": "+998901234567",
            "status": "active",
        })
        fetched = await svc.get_apartment(apt.id)
        assert fetched is not None
        assert fetched.id == apt.id

    async def test_update_apartment(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        apt = await svc.create_apartment({
            "title_uz": "Upd", "title_ru": "Upd", "title_en": "Upd",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "tenant_type": "family",
            "owner_name": "O", "owner_phone": "+998901234567",
            "status": "active",
        })
        updated = await svc.update_apartment(apt.id, {"price": 8000000, "rooms": 3})
        assert updated is not None
        assert updated.price == 8000000
        assert updated.rooms == 3

    async def test_change_status(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        apt = await svc.create_apartment({
            "title_uz": "St", "title_ru": "St", "title_en": "St",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "tenant_type": "family",
            "owner_name": "O", "owner_phone": "+998901234567",
            "status": "active",
        })
        changed = await svc.change_status(apt.id, "rented")
        assert changed is not None
        assert changed.status == "rented"

    async def test_delete_apartment(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        apt = await svc.create_apartment({
            "title_uz": "Del", "title_ru": "Del", "title_en": "Del",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "tenant_type": "family",
            "owner_name": "O", "owner_phone": "+998901234567",
            "status": "active",
        })
        deleted = await svc.delete_apartment(apt.id)
        assert deleted is True
        fetched = await svc.get_apartment(apt.id)
        assert fetched is None

    async def test_search(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        for i in range(3):
            await svc.create_apartment({
                "title_uz": f"A{i}", "title_ru": f"A{i}", "title_en": f"A{i}",
                "price": 5000000 * (i + 1), "currency": "UZS",
                "city_id": 1, "district_id": 1,
                "rooms": 2, "tenant_type": "family",
                "owner_name": "O", "owner_phone": "+998901234567",
                "status": "active",
            })
        results, total = await svc.search({"city_id": 1, "max_price": 8000000})
        assert total == 1
        assert len(results) == 1

    async def test_get_stats(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        stats = await svc.get_stats()
        assert isinstance(stats, dict)
        assert "total" in stats
        assert "active" in stats

    async def test_increment_views(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        apt = await svc.create_apartment({
            "title_uz": "V", "title_ru": "V", "title_en": "V",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "tenant_type": "family",
            "owner_name": "O", "owner_phone": "+998901234567",
            "status": "active",
        })
        await svc.increment_views(apt.id)
        fetched = await svc.get_apartment(apt.id)
        assert fetched.views_count >= 1

    async def test_add_photo(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        apt = await svc.create_apartment({
            "title_uz": "P", "title_ru": "P", "title_en": "P",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "tenant_type": "family",
            "owner_name": "O", "owner_phone": "+998901234567",
            "status": "active",
        })
        photo = await svc.add_photo(
            apartment_id=apt.id,
            telegram_file_id="file123",
            telegram_file_unique_id="unique123",
        )
        assert photo.apartment_id == apt.id
        assert photo.is_main is True

    async def test_get_photos(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        apt = await svc.create_apartment({
            "title_uz": "Ph", "title_ru": "Ph", "title_en": "Ph",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "tenant_type": "family",
            "owner_name": "O", "owner_phone": "+998901234567",
            "status": "active",
        })
        await svc.add_photo(apt.id, "f1", "u1")
        await svc.add_photo(apt.id, "f2", "u2")
        photos = await svc.get_photos(apt.id)
        assert len(photos) == 2

    async def test_get_premium_listings(self, session: AsyncSession):
        await self._setup(session)
        svc = ApartmentService(session)
        for i in range(2):
            await svc.create_apartment({
                "title_uz": f"P{i}", "title_ru": f"P{i}", "title_en": f"P{i}",
                "price": 5000000, "currency": "UZS",
                "city_id": 1, "district_id": 1,
                "rooms": 2, "tenant_type": "family",
                "owner_name": "O", "owner_phone": "+998901234567",
                "status": "active",
                "is_premium": True,
            })
        listings = await svc.get_premium_listings(limit=5)
        assert len(listings) >= 2


class TestFavoriteService:
    async def _setup(self, session: AsyncSession):
        session.add(City(id=1, name_uz="T", name_ru="T", name_en="T"))
        session.add(District(id=1, city_id=1, name_uz="D", name_ru="D", name_en="D"))
        await session.commit()

    async def _create_apt(self, session: AsyncSession):
        svc = ApartmentService(session)
        return await svc.create_apartment({
            "title_uz": "T", "title_ru": "T", "title_en": "T",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "tenant_type": "family",
            "owner_name": "O", "owner_phone": "+998901234567",
            "status": "active",
        })

    async def test_toggle_add(self, session: AsyncSession):
        await self._setup(session)
        fav_svc = FavoriteService(session)
        apt = await self._create_apt(session)
        result = await fav_svc.toggle_favorite(100, apt.id)
        assert result is True

    async def test_toggle_remove(self, session: AsyncSession):
        await self._setup(session)
        fav_svc = FavoriteService(session)
        apt = await self._create_apt(session)
        await fav_svc.toggle_favorite(100, apt.id)
        result = await fav_svc.toggle_favorite(100, apt.id)
        assert result is False

    async def test_add_favorite(self, session: AsyncSession):
        await self._setup(session)
        fav_svc = FavoriteService(session)
        apt = await self._create_apt(session)
        result = await fav_svc.add_favorite(200, apt.id)
        assert result is True
        result2 = await fav_svc.add_favorite(200, apt.id)
        assert result2 is False

    async def test_remove_favorite(self, session: AsyncSession):
        await self._setup(session)
        fav_svc = FavoriteService(session)
        apt = await self._create_apt(session)
        assert await fav_svc.remove_favorite(300, apt.id) is False
        await fav_svc.add_favorite(300, apt.id)
        assert await fav_svc.remove_favorite(300, apt.id) is True

    async def test_is_favorite(self, session: AsyncSession):
        await self._setup(session)
        fav_svc = FavoriteService(session)
        apt = await self._create_apt(session)
        assert await fav_svc.is_favorite(400, apt.id) is False
        await fav_svc.add_favorite(400, apt.id)
        assert await fav_svc.is_favorite(400, apt.id) is True

    async def test_get_user_favorites(self, session: AsyncSession):
        await self._setup(session)
        fav_svc = FavoriteService(session)
        apt = await self._create_apt(session)
        favs = await fav_svc.get_user_favorites(500)
        assert len(favs) == 0
        await fav_svc.add_favorite(500, apt.id)
        favs = await fav_svc.get_user_favorites(500)
        assert len(favs) == 1

    async def test_count_user_favorites(self, session: AsyncSession):
        await self._setup(session)
        fav_svc = FavoriteService(session)
        apt = await self._create_apt(session)
        assert await fav_svc.count_user_favorites(600) == 0
        await fav_svc.add_favorite(600, apt.id)
        assert await fav_svc.count_user_favorites(600) == 1


class TestNotificationService:
    async def test_create_notification(self, session: AsyncSession):
        svc = NotificationService(session)
        notif = await svc.create_notification(
            user_id=100,
            type="new_apartment",
            title_uz="Yangi e'lon",
            title_ru="Новое объявление",
            title_en="New listing",
            body_uz="Test",
            body_ru="Тест",
            body_en="Test",
        )
        assert notif.user_id == 100
        assert notif.type == "new_apartment"
        assert notif.is_read is False

    async def test_get_user_notifications(self, session: AsyncSession):
        svc = NotificationService(session)
        for i in range(5):
            await svc.create_notification(
                user_id=200, type="system",
                title_uz=f"Title {i}", title_ru=f"Title {i}", title_en=f"Title {i}",
            )
        notifications = await svc.get_user_notifications(user_id=200, limit=3)
        assert len(notifications) == 3

    async def test_get_unread_count(self, session: AsyncSession):
        svc = NotificationService(session)
        for i in range(3):
            await svc.create_notification(
                user_id=300, type="system",
                title_uz="T", title_ru="T", title_en="T",
            )
        count = await svc.get_unread_count(user_id=300)
        assert count == 3

    async def test_mark_as_read(self, session: AsyncSession):
        svc = NotificationService(session)
        notif = await svc.create_notification(
            user_id=400, type="system",
            title_uz="T", title_ru="T", title_en="T",
        )
        await svc.mark_as_read(notif.id)
        notifications = await svc.get_user_notifications(user_id=400)
        assert notifications[0].is_read is True

    async def test_mark_all_as_read(self, session: AsyncSession):
        svc = NotificationService(session)
        for i in range(3):
            await svc.create_notification(
                user_id=500, type="system",
                title_uz="T", title_ru="T", title_en="T",
            )
        await svc.mark_all_as_read(user_id=500)
        count = await svc.get_unread_count(user_id=500)
        assert count == 0


class TestAnalyticsService:
    async def test_get_dashboard_stats(self, session: AsyncSession):
        svc = AnalyticsService(session)
        stats = await svc.get_dashboard_stats()
        assert isinstance(stats, dict)
        assert "total" in stats
        assert "active" in stats
        assert "total_users" in stats

    async def test_get_daily_stats(self, session: AsyncSession):
        svc = AnalyticsService(session)
        stats = await svc.get_daily_stats(days=7)
        assert isinstance(stats, dict)
