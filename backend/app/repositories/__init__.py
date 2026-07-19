from typing import Any, Generic, Optional, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def create(self, **kwargs: Any) -> ModelType:
        instance = self.model(**kwargs)
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def get(self, id: int) -> Optional[ModelType]:
        return await self.session.get(self.model, id)

    async def get_by(self, **kwargs: Any) -> Optional[ModelType]:
        stmt = select(self.model).filter_by(**kwargs)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_list(
        self,
        skip: int = 0,
        limit: int = 20,
        filters: Optional[dict[str, Any]] = None,
        order_by: Optional[Any] = None,
        extra_filters: Optional[list[Any]] = None,
    ) -> tuple[list[ModelType], int]:
        query = select(self.model)
        count_query = select(func.count(self.model.id))

        if filters:
            for key, value in filters.items():
                if value is not None:
                    query = query.filter(getattr(self.model, key) == value)
                    count_query = count_query.filter(getattr(self.model, key) == value)

        if extra_filters:
            for f in extra_filters:
                if f is not None:
                    query = query.filter(f)
                    count_query = count_query.filter(f)

        if order_by is not None:
            query = query.order_by(order_by)
        else:
            query = query.order_by(self.model.id.desc())

        query = query.offset(skip).limit(limit)

        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        result = await self.session.execute(query)
        items = list(result.scalars().all())

        return items, total

    async def update(self, id: int, **kwargs: Any) -> Optional[ModelType]:
        instance = await self.get(id)
        if instance is None:
            return None
        for key, value in kwargs.items():
            if value is not None:
                setattr(instance, key, value)
        await self.session.flush()
        return instance

    async def delete(self, id: int) -> bool:
        instance = await self.get(id)
        if instance is None:
            return False
        await self.session.delete(instance)
        await self.session.flush()
        return True

    async def count(
        self,
        filters: Optional[dict[str, Any]] = None,
        extra_filters: Optional[list[Any]] = None,
    ) -> int:
        query = select(func.count(self.model.id))
        if filters:
            for key, value in filters.items():
                if value is not None:
                    query = query.filter(getattr(self.model, key) == value)
        if extra_filters:
            for f in extra_filters:
                if f is not None:
                    query = query.filter(f)
        result = await self.session.execute(query)
        return result.scalar() or 0

    async def exists(self, **kwargs: Any) -> bool:
        stmt = select(self.model).filter_by(**kwargs).limit(1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None
