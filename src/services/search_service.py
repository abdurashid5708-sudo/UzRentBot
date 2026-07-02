import json
import uuid
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.apartment_service import ApartmentService
from src.repositories.search_repo import SearchRepository

# Global memory cache
_memory_cache: dict[str, Any] = {}


class SearchService:
    def __init__(self, session: AsyncSession):
        self.apartment_service = ApartmentService(session)
        self.search_repo = SearchRepository(session)

    async def execute_search(
        self, user_id: int, filters: dict[str, Any]
    ) -> tuple[list, int]:
        apartments, total = await self.apartment_service.search(filters)
        apartment_ids = [str(a.id) for a in apartments]
        
        results_key = f"search:results:{user_id}"
        if apartment_ids:
            _memory_cache[results_key] = apartment_ids
        else:
            _memory_cache.pop(results_key, None)
            
        position_key = f"search:position:{user_id}"
        _memory_cache[position_key] = 0
        
        await self.search_repo.record_search(user_id, filters, total)
        return apartments, total

    async def get_next_apartment_id(self, user_id: int) -> str | None:
        results_key = f"search:results:{user_id}"
        position_key = f"search:position:{user_id}"
        
        results = _memory_cache.get(results_key, [])
        results_len = len(results)
        if results_len == 0:
            return None
            
        current = _memory_cache.get(position_key, 0)
        current += 1
        
        if current >= results_len:
            return None
            
        _memory_cache[position_key] = current
        return results[current]

    async def get_previous_apartment_id(self, user_id: int) -> str | None:
        results_key = f"search:results:{user_id}"
        position_key = f"search:position:{user_id}"
        
        current = _memory_cache.get(position_key, 0)
        if current <= 0:
            return None
            
        current -= 1
        _memory_cache[position_key] = current
        
        results = _memory_cache.get(results_key, [])
        if current < len(results):
            return results[current]
        return None

    async def get_current_position(self, user_id: int) -> tuple[int, int]:
        results_key = f"search:results:{user_id}"
        position_key = f"search:position:{user_id}"
        
        results = _memory_cache.get(results_key, [])
        total = len(results)
        
        if total == 0:
            return 0, 0
            
        current = _memory_cache.get(position_key, 0)
        return current + 1, total

    async def get_current_apartment_id(self, user_id: int) -> str | None:
        results_key = f"search:results:{user_id}"
        position_key = f"search:position:{user_id}"
        
        current = _memory_cache.get(position_key, 0)
        results = _memory_cache.get(results_key, [])
        
        if current < len(results):
            return results[current]
        return None

    async def save_filter_state(self, user_id: int, filters: dict[str, Any]) -> None:
        key = f"filter:state:{user_id}"
        _memory_cache[key] = json.dumps(filters, default=str)

    async def get_filter_state(self, user_id: int) -> dict[str, Any]:
        key = f"filter:state:{user_id}"
        data = _memory_cache.get(key)
        if data:
            return json.loads(data)
        return {}

    async def clear_search(self, user_id: int) -> None:
        _memory_cache.pop(f"search:results:{user_id}", None)
        _memory_cache.pop(f"search:position:{user_id}", None)
