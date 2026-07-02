import os
import uuid
import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.city import City
from src.models.district import District
from src.services.search_service import SearchService
from src.services.apartment_service import ApartmentService


pytestmark = pytest.mark.asyncio


@pytest.fixture(autouse=True)
def setup_redis_env():
    os.environ["REDIS_URL"] = "memory://"
    yield
    os.environ.pop("REDIS_URL", None)


class TestSearchService:
    async def _setup_data(self, session: AsyncSession):
        session.add(City(id=1, name_uz="Toshkent", name_ru="Ташкент", name_en="Tashkent"))
        session.add(District(id=1, city_id=1, name_uz="Mirzo", name_ru="Мирзо", name_en="Mirzo"))
        await session.commit()

    async def _create_apt(self, session: AsyncSession, **kwargs):
        svc = ApartmentService(session)
        data = {
            "title_uz": "Test", "title_ru": "Тест", "title_en": "Test",
            "price": 5000000, "currency": "UZS",
            "city_id": 1, "district_id": 1,
            "rooms": 2, "area": 45.0, "floor": 3, "total_floors": 9,
            "tenant_type": "family",
            "owner_name": "Owner", "owner_phone": "+998901234567",
            "status": "active",
        }
        data.update(kwargs)
        return await svc.create_apartment(data)

    async def test_execute_search_stores_ids_in_redis(self, session: AsyncSession):
        await self._setup_data(session)
        svc = SearchService(session)
        for i in range(3):
            await self._create_apt(session, title_uz=f"APT {i}")
        apartments, total = await svc.execute_search(100, {"city_id": 1})
        assert total == 3
        assert len(apartments) == 3

    async def test_execute_search_with_no_results(self, session: AsyncSession):
        svc = SearchService(session)
        apartments, total = await svc.execute_search(200, {"city_id": 999})
        assert total == 0
        assert apartments == []

    async def test_save_and_get_filter_state(self, session: AsyncSession):
        svc = SearchService(session)
        filters = {"city_id": 1, "min_price": 3000000, "rooms": 2}
        await svc.save_filter_state(300, filters)
        loaded = await svc.get_filter_state(300)
        assert loaded["city_id"] == 1
        assert loaded["min_price"] == 3000000
        assert loaded["rooms"] == 2

    async def test_get_filter_state_empty(self, session: AsyncSession):
        svc = SearchService(session)
        state = await svc.get_filter_state(99999)
        assert state == {}

    async def test_navigation_next_and_prev(self, session: AsyncSession):
        await self._setup_data(session)
        svc = SearchService(session)
        for i in range(5):
            await self._create_apt(session, title_uz=f"Nav {i}")
        results, total = await svc.execute_search(400, {"city_id": 1})
        assert total == 5
        ids = [str(a.id) for a in results]

        pos, total = await svc.get_current_position(400)
        assert pos == 1
        assert total == 5

        next_id = await svc.get_next_apartment_id(400)
        assert next_id == ids[1]

        next_id = await svc.get_next_apartment_id(400)
        assert next_id == ids[2]

        prev_id = await svc.get_previous_apartment_id(400)
        assert prev_id == ids[1]

    async def test_navigation_bounds(self, session: AsyncSession):
        await self._setup_data(session)
        svc = SearchService(session)
        a = await self._create_apt(session)
        await svc.execute_search(500, {"city_id": 1})

        prev_id = await svc.get_previous_apartment_id(500)
        assert prev_id is None

        next_id = await svc.get_next_apartment_id(500)
        assert next_id is None

    async def test_get_current_apartment_id(self, session: AsyncSession):
        await self._setup_data(session)
        svc = SearchService(session)
        a = await self._create_apt(session)
        await svc.execute_search(600, {"city_id": 1})

        current_id = await svc.get_current_apartment_id(600)
        assert current_id == str(a.id)

    async def test_get_current_apartment_id_no_search(self, session: AsyncSession):
        svc = SearchService(session)
        current_id = await svc.get_current_apartment_id(700)
        assert current_id is None

    async def test_clear_search(self, session: AsyncSession):
        await self._setup_data(session)
        svc = SearchService(session)
        await self._create_apt(session)
        await svc.execute_search(800, {"city_id": 1})
        await svc.clear_search(800)
        current_id = await svc.get_current_apartment_id(800)
        assert current_id is None

    async def test_position_tracking(self, session: AsyncSession):
        await self._setup_data(session)
        svc = SearchService(session)
        for i in range(3):
            await self._create_apt(session, title_uz=f"Pos {i}")
        await svc.execute_search(900, {"city_id": 1})

        pos, total = await svc.get_current_position(900)
        assert pos == 1
        assert total == 3

        await svc.get_next_apartment_id(900)
        pos, total = await svc.get_current_position(900)
        assert pos == 2
        assert total == 3

        await svc.get_next_apartment_id(900)
        pos, total = await svc.get_current_position(900)
        assert pos == 3
        assert total == 3

        next_id = await svc.get_next_apartment_id(900)
        assert next_id is None

    async def test_position_no_results(self, session: AsyncSession):
        svc = SearchService(session)
        await svc.execute_search(950, {"city_id": 999})
        pos, total = await svc.get_current_position(950)
        assert pos == 0
        assert total == 0
