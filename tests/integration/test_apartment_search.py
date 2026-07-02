import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.city import City
from src.models.district import District
from src.repositories.apartment_repo import ApartmentRepository


pytestmark = pytest.mark.asyncio


class TestComplexApartmentSearch:
    @pytest.fixture(autouse=True)
    async def setup_locations(self, session: AsyncSession):
        session.add(City(id=1, name_uz="Toshkent", name_ru="Ташкент", name_en="Tashkent"))
        session.add(City(id=2, name_uz="Samarqand", name_ru="Самарканд", name_en="Samarkand"))
        session.add(District(id=1, city_id=1, name_uz="Mirzo Ulug'bek", name_ru="Мирзо Улугбек", name_en="Mirzo Ulugbek"))
        session.add(District(id=2, city_id=1, name_uz="Chilonzor", name_ru="Чиланзар", name_en="Chilanzar"))
        session.add(District(id=3, city_id=2, name_uz="Temiryo'l", name_ru="Темирйул", name_en="Temiryol"))
        await session.commit()

    async def _create_apt(self, repo: ApartmentRepository, **kwargs):
        data = {
            "title_uz": "Test", "title_ru": "Тест", "title_en": "Test",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "area": 45.0, "floor": 3, "total_floors": 9,
            "tenant_type": "family",
            "owner_name": "Owner", "owner_phone": "+998901234567",
            "status": "active",
            "has_elevator": False, "has_parking": False,
            "has_air_conditioner": False, "has_wifi": False,
            "is_furnished": False, "smoking_allowed": False,
            "pets_allowed": False,
        }
        data.update(kwargs)
        if "id" not in data:
            data["id"] = uuid.uuid4()
        return await repo.create(**data)

    async def test_multi_city_search(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        await self._create_apt(repo, city_id=1, title_uz="Toshkent apt")
        await self._create_apt(repo, city_id=2, title_uz="Samarqand apt")
        results, total = await repo.search({"city_id": 1})
        assert total == 1
        assert results[0].title_uz == "Toshkent apt"

        results, total = await repo.search({"city_id": 2})
        assert total == 1
        assert results[0].title_uz == "Samarqand apt"

    async def test_combined_price_and_rooms(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        for price, rooms in [(3000000, 1), (5000000, 2), (7000000, 2), (10000000, 3)]:
            await self._create_apt(repo, price=price, rooms=rooms, title_uz=f"Apt {price} {rooms}")
        results, total = await repo.search({"min_price": 4000000, "max_price": 8000000, "rooms": 2})
        assert total == 2
        assert {r.price for r in results} == {5000000, 7000000}

    async def test_combined_amenities_search(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        a1 = await self._create_apt(repo, title_uz="Full", has_elevator=True, has_parking=True, has_wifi=True, is_furnished=True)
        a2 = await self._create_apt(repo, title_uz="Partial", has_elevator=True, has_parking=False, has_wifi=True)
        a3 = await self._create_apt(repo, title_uz="Minimal")

        results, total = await repo.search({"has_elevator": True, "has_parking": True, "has_wifi": True})
        assert total == 1
        assert results[0].id == a1.id

        results, total = await repo.search({"has_elevator": True})
        assert total == 2

    async def test_tenant_type_and_pets(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        a1 = await self._create_apt(repo, title_uz="Family with pets", tenant_type="family", pets_allowed=True)
        a2 = await self._create_apt(repo, title_uz="Students no pets", tenant_type="students", pets_allowed=False)
        a3 = await self._create_apt(repo, title_uz="Family no pets", tenant_type="family", pets_allowed=False)

        results, total = await repo.search({"tenant_type": "family", "pets_allowed": True})
        assert total == 1
        assert results[0].id == a1.id

        results, total = await repo.search({"tenant_type": "family", "pets_allowed": False})
        assert total == 1
        assert results[0].id == a3.id

    async def test_area_range_search(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        a1 = await self._create_apt(repo, area=30.0, title_uz="Small")
        a2 = await self._create_apt(repo, area=60.0, title_uz="Medium")
        a3 = await self._create_apt(repo, area=100.0, title_uz="Large")

        results, total = await repo.search({"min_area": 40, "max_area": 80})
        assert total == 1
        assert results[0].id == a2.id

        results, total = await repo.search({"min_area": 80})
        assert total == 1
        assert results[0].id == a3.id

        results, total = await repo.search({"max_area": 50})
        assert total == 1
        assert results[0].id == a1.id

    async def test_smoking_and_pets_filters(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        a1 = await self._create_apt(repo, smoking_allowed=True, title_uz="Smoking OK")
        a2 = await self._create_apt(repo, smoking_allowed=False, title_uz="No smoking")

        results, total = await repo.search({"smoking_allowed": True})
        assert total == 1
        assert results[0].id == a1.id

        results, total = await repo.search({"smoking_allowed": False})
        assert total == 1
        assert results[0].id == a2.id

    async def test_district_filter(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        a1 = await self._create_apt(repo, district_id=1, title_uz="Mirzo")
        a2 = await self._create_apt(repo, district_id=2, title_uz="Chilonzor")

        results, total = await repo.search({"district_id": 1})
        assert total == 1
        assert results[0].id == a1.id

    async def test_status_filter_not_active(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        a1 = await self._create_apt(repo, status="active", title_uz="Active")
        a2 = await self._create_apt(repo, status="rented", title_uz="Rented")
        a3 = await self._create_apt(repo, status="reserved", title_uz="Reserved")

        results, total = await repo.search({"status": "active"})
        assert total == 1
        assert results[0].id == a1.id

        results, total = await repo.search({"status": "rented"})
        assert total == 1
        assert results[0].id == a2.id

        results, total = await repo.search({"status": "reserved"})
        assert total == 1
        assert results[0].id == a3.id

    async def test_pagination_offset(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        for i in range(10):
            await self._create_apt(repo, title_uz=f"Apt {i}")
        page1, total = await repo.search({"city_id": 1}, offset=0, limit=4)
        assert len(page1) == 4
        page2, total = await repo.search({"city_id": 1}, offset=4, limit=4)
        assert len(page2) == 4
        page3, total = await repo.search({"city_id": 1}, offset=8, limit=4)
        assert len(page3) == 2

        all_ids = [a.id for a in page1 + page2 + page3]
        assert len(set(all_ids)) == 10

    async def test_premium_at_top(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        normal = await self._create_apt(repo, is_premium=False, title_uz="Normal")
        premium = await self._create_apt(repo, is_premium=True, title_uz="Premium")
        results, total = await repo.search({"city_id": 1})
        assert results[0].id == premium.id

    async def test_every_filter_combined(self, session: AsyncSession):
        repo = ApartmentRepository(session)
        matching = await self._create_apt(
            repo,
            title_uz="Perfect Match",
            city_id=1, district_id=1,
            price=5000000, rooms=2, area=50.0,
            floor=5, tenant_type="family",
            has_elevator=True, has_parking=True, has_wifi=True,
            is_furnished=True, has_air_conditioner=True,
            smoking_allowed=False, pets_allowed=False,
            is_premium=True, is_verified=True,
        )
        await self._create_apt(
            repo,
            title_uz="Wrong district",
            city_id=1, district_id=2,
        )
        await self._create_apt(
            repo,
            title_uz="Wrong price",
            city_id=1, district_id=1, price=15000000,
        )

        results, total = await repo.search({
            "city_id": 1,
            "district_id": 1,
            "min_price": 4000000,
            "max_price": 8000000,
            "rooms": 2,
            "min_area": 40,
            "max_area": 60,
            "floor": 5,
            "tenant_type": "family",
            "has_elevator": True,
            "has_parking": True,
            "has_wifi": True,
            "is_furnished": True,
            "has_air_conditioner": True,
            "smoking_allowed": False,
            "pets_allowed": False,
            "is_premium": True,
            "is_verified": True,
        })
        assert total == 1
        assert results[0].id == matching.id
