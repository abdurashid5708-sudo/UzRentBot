import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.user import User
from src.models.city import City
from src.models.district import District
from src.models.apartment import Apartment
from src.models.favorite import Favorite
from src.models.photo import ApartmentPhoto
from src.models.search_history import SearchHistory
from src.repositories.user_repo import UserRepository
from src.repositories.apartment_repo import ApartmentRepository
from src.repositories.favorite_repo import FavoriteRepository
from src.repositories.photo_repo import PhotoRepository
from src.repositories.search_repo import SearchRepository


pytestmark = pytest.mark.asyncio


class TestUserRepository:
    async def test_create_user(self, session: AsyncSession):
        repo = UserRepository(session)
        user = await repo.create_from_telegram(
            telegram_id=12345,
            first_name="Ali",
            last_name="Valiyev",
            username="ali",
            language_code="uz",
        )
        assert user.telegram_id == 12345
        assert user.first_name == "Ali"
        assert user.language_code == "uz"
        assert user.is_admin is False
        assert user.id is not None

    async def test_get_by_telegram_id(self, session: AsyncSession):
        repo = UserRepository(session)
        await repo.create_from_telegram(telegram_id=54321, first_name="Test")
        user = await repo.get_by_telegram_id(54321)
        assert user is not None
        assert user.first_name == "Test"

    async def test_get_by_telegram_id_not_found(self, session: AsyncSession):
        repo = UserRepository(session)
        user = await repo.get_by_telegram_id(99999)
        assert user is None

    async def test_update_language(self, session: AsyncSession):
        repo = UserRepository(session)
        user = await repo.create_from_telegram(telegram_id=111, first_name="A")
        updated = await repo.update_language(111, "en")
        assert updated is not None
        assert updated.language_code == "en"

    async def test_set_admin(self, session: AsyncSession):
        repo = UserRepository(session)
        await repo.create_from_telegram(telegram_id=222, first_name="B")
        admin = await repo.set_admin(222, True)
        assert admin is not None
        assert admin.is_admin is True

    async def test_get_active_admins(self, session: AsyncSession):
        repo = UserRepository(session)
        await repo.create_from_telegram(telegram_id=1, first_name="Admin1")
        await repo.set_admin(1, True)
        await repo.create_from_telegram(telegram_id=2, first_name="Admin2")
        await repo.set_admin(2, True)
        await repo.create_from_telegram(telegram_id=3, first_name="User")
        admins = await repo.get_active_admins()
        assert len(admins) == 2

    async def test_get_all_active_users(self, session: AsyncSession):
        repo = UserRepository(session)
        for i in range(5):
            await repo.create_from_telegram(telegram_id=1000 + i, first_name=f"U{i}")
        users = await repo.get_all_active_users()
        assert len(users) == 5

    async def test_count_active_users(self, session: AsyncSession):
        repo = UserRepository(session)
        for i in range(3):
            await repo.create_from_telegram(telegram_id=2000 + i, first_name=f"U{i}")
        count = await repo.count_active_users()
        assert count == 3

    async def test_search_by_username(self, session: AsyncSession):
        repo = UserRepository(session)
        await repo.create_from_telegram(telegram_id=1, first_name="A", username="john")
        await repo.create_from_telegram(telegram_id=2, first_name="B", username="johnny")
        await repo.create_from_telegram(telegram_id=3, first_name="C", username="doe")
        results = await repo.search_by_username("john")
        assert len(results) == 2

    async def test_base_repo_get_many(self, session: AsyncSession):
        repo = UserRepository(session)
        for i in range(10):
            await repo.create_from_telegram(telegram_id=3000 + i, first_name=f"U{i}")
        users = await repo.get_many(limit=5)
        assert len(users) == 5


class TestApartmentRepository:
    async def _setup_data(self, session: AsyncSession):
        session.add(City(id=1, name_uz="Toshkent", name_ru="Ташкент", name_en="Tashkent"))
        session.add(District(id=1, city_id=1, name_uz="Mirzo", name_ru="Мирзо", name_en="Mirzo"))
        await session.commit()

    async def test_create_apartment(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        apt_id = uuid.uuid4()
        apt = await repo.create(
            id=apt_id,
            title_uz="Test",
            title_ru="Тест",
            title_en="Test",
            price=5000000,
            currency="UZS",
            city_id=1,
            district_id=1,
            address="Address 1",
            rooms=2,
            area=45.0,
            floor=3,
            total_floors=9,
            tenant_type="family",
            owner_name="Owner",
            owner_phone="+998901234567",
            status="active",
        )
        assert apt.id == apt_id
        assert apt.rooms == 2
        assert apt.price == 5000000

    async def test_search_by_city(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        for i in range(3):
            await repo.create(
                id=uuid.uuid4(),
                title_uz=f"Apt {i}",
                title_ru=f"Апт {i}",
                title_en=f"Apt {i}",
                price=5000000,
                currency="UZS",
                city_id=1,
                district_id=1,
                rooms=2,
                tenant_type="family",
                owner_name="O",
                owner_phone="+998901234567",
                status="active",
            )
        results, total = await repo.search({"city_id": 1})
        assert total == 3
        assert len(results) == 3

    async def test_search_with_price_filter(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        for price in [3000000, 5000000, 10000000]:
            await repo.create(
                id=uuid.uuid4(),
                title_uz=f"Apt {price}",
                title_ru=f"Апт {price}",
                title_en=f"Apt {price}",
                price=price,
                currency="UZS",
                city_id=1,
                district_id=1,
                rooms=2,
                tenant_type="family",
                owner_name="O",
                owner_phone="+998901234567",
                status="active",
            )
        results, total = await repo.search({"min_price": 4000000, "max_price": 8000000})
        assert total == 1
        assert results[0].price == 5000000

    async def test_search_with_rooms_filter(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        for rooms in [1, 2, 3]:
            await repo.create(
                id=uuid.uuid4(),
                title_uz=f"Apt {rooms}",
                title_ru=f"Апт {rooms}",
                title_en=f"Apt {rooms}",
                price=5000000,
                currency="UZS",
                city_id=1,
                district_id=1,
                rooms=rooms,
                tenant_type="family",
                owner_name="O",
                owner_phone="+998901234567",
                status="active",
            )
        results, total = await repo.search({"rooms": 2})
        assert total == 1
        assert results[0].rooms == 2

    async def test_search_with_tenant_type_filter(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        for tenant in ["family", "students", "girls"]:
            await repo.create(
                id=uuid.uuid4(),
                title_uz=f"Apt {tenant}",
                title_ru=f"Апт {tenant}",
                title_en=f"Apt {tenant}",
                price=5000000,
                currency="UZS",
                city_id=1,
                district_id=1,
                rooms=2,
                tenant_type=tenant,
                owner_name="O",
                owner_phone="+998901234567",
                status="active",
            )
        results, total = await repo.search({"tenant_type": "students"})
        assert total == 1
        assert results[0].tenant_type == "students"

    async def test_search_with_amenities(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        a1 = await repo.create(
            id=uuid.uuid4(), title_uz="A1", title_ru="A1", title_en="A1",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
            has_elevator=True, has_parking=True,
        )
        a2 = await repo.create(
            id=uuid.uuid4(), title_uz="A2", title_ru="A2", title_en="A2",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
            has_elevator=False, has_parking=False,
        )
        results, total = await repo.search({"has_elevator": True, "has_parking": True})
        assert total == 1
        assert results[0].id == a1.id

    async def test_search_premium_only(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        a1 = await repo.create(
            id=uuid.uuid4(), title_uz="Premium", title_ru="Premium", title_en="Premium",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active", is_premium=True,
        )
        a2 = await repo.create(
            id=uuid.uuid4(), title_uz="Normal", title_ru="Normal", title_en="Normal",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active", is_premium=False,
        )
        results, total = await repo.search({"is_premium": True})
        assert total == 1
        assert results[0].is_premium is True

    async def test_search_verified_only(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        a1 = await repo.create(
            id=uuid.uuid4(), title_uz="V", title_ru="V", title_en="V",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active", is_verified=True,
        )
        a2 = await repo.create(
            id=uuid.uuid4(), title_uz="N", title_ru="N", title_en="N",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active", is_verified=False,
        )
        results, total = await repo.search({"is_verified": True})
        assert total == 1
        assert results[0].is_verified is True

    async def test_search_pagination(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        for i in range(10):
            await repo.create(
                id=uuid.uuid4(), title_uz=f"A{i}", title_ru=f"A{i}", title_en=f"A{i}",
                price=5000000, currency="UZS", city_id=1, district_id=1,
                rooms=2, tenant_type="anyone", owner_name="O",
                owner_phone="+998901234567", status="active",
            )
        results, total = await repo.search({"city_id": 1}, offset=0, limit=3)
        assert total == 10
        assert len(results) == 3

    async def test_search_only_active_by_default(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        await repo.create(
            id=uuid.uuid4(), title_uz="Active", title_ru="Active", title_en="Active",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        await repo.create(
            id=uuid.uuid4(), title_uz="Rented", title_ru="Rented", title_en="Rented",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="rented",
        )
        results, total = await repo.search({"city_id": 1})
        assert total == 1
        assert results[0].status == "active"

    async def test_get_by_city(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        await repo.create(
            id=uuid.uuid4(), title_uz="A1", title_ru="A1", title_en="A1",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        results = await repo.get_by_city(1)
        assert len(results) == 1

    async def test_get_premium_active(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        for i in range(2):
            await repo.create(
                id=uuid.uuid4(), title_uz=f"P{i}", title_ru=f"P{i}", title_en=f"P{i}",
                price=5000000, currency="UZS", city_id=1, district_id=1,
                rooms=2, tenant_type="anyone", owner_name="O",
                owner_phone="+998901234567", status="active", is_premium=True,
            )
        results = await repo.get_premium_active()
        assert len(results) == 2

    async def test_get_stats(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        await repo.create(
            id=uuid.uuid4(), title_uz="A1", title_ru="A1", title_en="A1",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        stats = await repo.get_stats()
        assert stats["total"] >= 1
        assert stats["active"] >= 1

    async def test_update_apartment(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        apt = await repo.create(
            id=uuid.uuid4(), title_uz="Old", title_ru="Old", title_en="Old",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        updated = await repo.update({"id": apt.id}, {"price": 8000000, "rooms": 3})
        assert updated is not None
        assert updated.price == 8000000
        assert updated.rooms == 3

    async def test_delete_apartment(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        apt = await repo.create(
            id=uuid.uuid4(), title_uz="Del", title_ru="Del", title_en="Del",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        deleted = await repo.delete(id=apt.id)
        assert deleted is True
        fetched = await repo.get_by_id(apt.id)
        assert fetched is None

    async def test_search_sort_newest(self, session: AsyncSession):
        from datetime import datetime, timezone
        import time
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        a1 = await repo.create(
            id=uuid.uuid4(), title_uz="Old", title_ru="Old", title_en="Old",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
            published_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )
        a2 = await repo.create(
            id=uuid.uuid4(), title_uz="New", title_ru="New", title_en="New",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
            published_at=datetime(2024, 6, 1, tzinfo=timezone.utc),
        )
        results, _ = await repo.search({"sort": "newest"})
        assert results[0].id == a2.id

    async def test_search_sort_price_asc(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        a1 = await repo.create(
            id=uuid.uuid4(), title_uz="Exp", title_ru="Exp", title_en="Exp",
            price=10000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        a2 = await repo.create(
            id=uuid.uuid4(), title_uz="Chp", title_ru="Chp", title_en="Chp",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        results, _ = await repo.search({"sort": "price_asc"})
        assert results[0].id == a2.id

    async def test_search_sort_price_desc(self, session: AsyncSession):
        await self._setup_data(session)
        repo = ApartmentRepository(session)
        a1 = await repo.create(
            id=uuid.uuid4(), title_uz="Exp", title_ru="Exp", title_en="Exp",
            price=10000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        a2 = await repo.create(
            id=uuid.uuid4(), title_uz="Chp", title_ru="Chp", title_en="Chp",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        results, _ = await repo.search({"sort": "price_desc"})
        assert results[0].id == a1.id


class TestFavoriteRepository:
    async def _setup(self, session: AsyncSession):
        session.add(City(id=1, name_uz="T", name_ru="T", name_en="T"))
        session.add(District(id=1, city_id=1, name_uz="D", name_ru="D", name_en="D"))
        await session.commit()

    async def test_add_favorite(self, session: AsyncSession):
        await self._setup(session)
        fav_repo = FavoriteRepository(session)
        apt_repo = ApartmentRepository(session)
        apt = await apt_repo.create(
            id=uuid.uuid4(), title_uz="T", title_ru="T", title_en="T",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        fav = await fav_repo.add_favorite(user_id=100, apartment_id=apt.id)
        assert fav is not None
        assert fav.user_id == 100
        assert fav.apartment_id == apt.id

    async def test_add_duplicate_favorite_returns_existing(self, session: AsyncSession):
        await self._setup(session)
        fav_repo = FavoriteRepository(session)
        apt_repo = ApartmentRepository(session)
        apt = await apt_repo.create(
            id=uuid.uuid4(), title_uz="T", title_ru="T", title_en="T",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        fav1 = await fav_repo.add_favorite(user_id=100, apartment_id=apt.id)
        fav2 = await fav_repo.add_favorite(user_id=100, apartment_id=apt.id)
        assert fav1 is not None
        assert fav2 is not None
        assert fav1.user_id == fav2.user_id
        assert fav1.apartment_id == fav2.apartment_id

    async def test_remove_favorite(self, session: AsyncSession):
        await self._setup(session)
        fav_repo = FavoriteRepository(session)
        apt_repo = ApartmentRepository(session)
        apt = await apt_repo.create(
            id=uuid.uuid4(), title_uz="T", title_ru="T", title_en="T",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        await fav_repo.add_favorite(user_id=100, apartment_id=apt.id)
        removed = await fav_repo.remove_favorite(user_id=100, apartment_id=apt.id)
        assert removed is True
        is_fav = await fav_repo.is_favorite(user_id=100, apartment_id=apt.id)
        assert is_fav is False

    async def test_remove_nonexistent_favorite(self, session: AsyncSession):
        fav_repo = FavoriteRepository(session)
        removed = await fav_repo.remove_favorite(user_id=100, apartment_id=uuid.uuid4())
        assert removed is False

    async def test_is_favorite(self, session: AsyncSession):
        await self._setup(session)
        fav_repo = FavoriteRepository(session)
        apt_repo = ApartmentRepository(session)
        apt = await apt_repo.create(
            id=uuid.uuid4(), title_uz="T", title_ru="T", title_en="T",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        assert await fav_repo.is_favorite(user_id=100, apartment_id=apt.id) is False
        await fav_repo.add_favorite(user_id=100, apartment_id=apt.id)
        assert await fav_repo.is_favorite(user_id=100, apartment_id=apt.id) is True

    async def test_get_user_favorites(self, session: AsyncSession):
        await self._setup(session)
        fav_repo = FavoriteRepository(session)
        apt_repo = ApartmentRepository(session)
        apt1 = await apt_repo.create(
            id=uuid.uuid4(), title_uz="A1", title_ru="A1", title_en="A1",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        apt2 = await apt_repo.create(
            id=uuid.uuid4(), title_uz="A2", title_ru="A2", title_en="A2",
            price=6000000, currency="UZS", city_id=1, district_id=1,
            rooms=3, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        await fav_repo.add_favorite(user_id=200, apartment_id=apt1.id)
        await fav_repo.add_favorite(user_id=200, apartment_id=apt2.id)
        favs = await fav_repo.get_user_favorites(user_id=200)
        assert len(favs) == 2

    async def test_count_user_favorites(self, session: AsyncSession):
        await self._setup(session)
        fav_repo = FavoriteRepository(session)
        apt_repo = ApartmentRepository(session)
        apt = await apt_repo.create(
            id=uuid.uuid4(), title_uz="T", title_ru="T", title_en="T",
            price=5000000, currency="UZS", city_id=1, district_id=1,
            rooms=2, tenant_type="anyone", owner_name="O",
            owner_phone="+998901234567", status="active",
        )
        await fav_repo.add_favorite(user_id=300, apartment_id=apt.id)
        count = await fav_repo.count_user_favorites(user_id=300)
        assert count == 1


class TestPhotoRepository:
    async def test_create_photo(self, session: AsyncSession):
        apt_id = uuid.uuid4()
        repo = PhotoRepository(session)
        photo = await repo.create(
            apartment_id=apt_id,
            telegram_file_id="file123",
            telegram_file_unique_id="unique123",
            sort_order=0,
            is_main=True,
        )
        assert photo.apartment_id == apt_id
        assert photo.telegram_file_id == "file123"
        assert photo.is_main is True

    async def test_get_by_apartment(self, session: AsyncSession):
        apt_id = uuid.uuid4()
        repo = PhotoRepository(session)
        for i in range(3):
            await repo.create(
                apartment_id=apt_id,
                telegram_file_id=f"file{i}",
                telegram_file_unique_id=f"unique{i}",
                sort_order=i,
            )
        photos = await repo.get_by_apartment(apt_id)
        assert len(photos) == 3

    async def test_get_main_photo(self, session: AsyncSession):
        apt_id = uuid.uuid4()
        repo = PhotoRepository(session)
        p1 = await repo.create(
            apartment_id=apt_id, telegram_file_id="f1",
            telegram_file_unique_id="u1", is_main=False,
        )
        p2 = await repo.create(
            apartment_id=apt_id, telegram_file_id="f2",
            telegram_file_unique_id="u2", is_main=True,
        )
        main = await repo.get_main_photo(apt_id)
        assert main is not None
        assert main.id == p2.id

    async def test_set_main_photo(self, session: AsyncSession):
        apt_id = uuid.uuid4()
        repo = PhotoRepository(session)
        p1 = await repo.create(
            apartment_id=apt_id, telegram_file_id="f1",
            telegram_file_unique_id="u1", is_main=True,
        )
        p2 = await repo.create(
            apartment_id=apt_id, telegram_file_id="f2",
            telegram_file_unique_id="u2", is_main=False,
        )
        await repo.set_main_photo(p2.id, apt_id)
        main = await repo.get_main_photo(apt_id)
        assert main is not None
        assert main.id == p2.id

    async def test_count_by_apartment(self, session: AsyncSession):
        apt_id = uuid.uuid4()
        repo = PhotoRepository(session)
        for i in range(2):
            await repo.create(
                apartment_id=apt_id,
                telegram_file_id=f"f{i}",
                telegram_file_unique_id=f"u{i}",
            )
        count = await repo.count_by_apartment(apt_id)
        assert count == 2

    async def test_delete_by_apartment(self, session: AsyncSession):
        apt_id = uuid.uuid4()
        repo = PhotoRepository(session)
        await repo.create(
            apartment_id=apt_id, telegram_file_id="f1",
            telegram_file_unique_id="u1",
        )
        await repo.delete_by_apartment(apt_id)
        photos = await repo.get_by_apartment(apt_id)
        assert len(photos) == 0


class TestSearchRepository:
    async def test_record_search(self, session: AsyncSession):
        repo = SearchRepository(session)
        record = await repo.record_search(
            user_id=100, filters={"city_id": 1, "rooms": 2}, results_count=5
        )
        assert record.user_id == 100
        assert record.results_count == 5
        assert record.filters == {"city_id": 1, "rooms": 2}

    async def test_get_user_history(self, session: AsyncSession):
        repo = SearchRepository(session)
        for i in range(5):
            await repo.record_search(
                user_id=200, filters={"city_id": i}, results_count=i * 10
            )
        history = await repo.get_user_history(user_id=200, limit=3)
        assert len(history) == 3
