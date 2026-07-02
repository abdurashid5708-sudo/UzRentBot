from typing import Any, Generic, TypeVar
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.sql import func

ModelType = TypeVar("ModelType")


class BaseRepository(Generic[ModelType]):
    def __init__(self, session: AsyncSession, model_class: type[ModelType]):
        self.session = session
        self.model_class = model_class

    async def create(self, **kwargs) -> ModelType:
        instance = self.model_class(**kwargs)
        self.session.add(instance)
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def get(self, **filters) -> ModelType | None:
        query = select(self.model_class).filter_by(**filters)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_many(
        self, offset: int = 0, limit: int = 100, order_by: str | None = None, **filters
    ) -> list[ModelType]:
        query = select(self.model_class).filter_by(**filters)
        if order_by:
            col = getattr(self.model_class, order_by, None)
            if col is not None:
                query = query.order_by(col)
        query = query.offset(offset).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def update(self, filters: dict, update_data: dict) -> ModelType | None:
        instance = await self.get(**filters)
        if instance is None:
            return None
        for key, value in update_data.items():
            setattr(instance, key, value)
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def delete(self, **filters) -> bool:
        instance = await self.get(**filters)
        if instance is None:
            return False
        await self.session.delete(instance)
        await self.session.commit()
        return True

    async def count(self, **filters) -> int:
        query = select(func.count()).select_from(self.model_class).filter_by(**filters)
        result = await self.session.execute(query)
        return result.scalar() or 0
