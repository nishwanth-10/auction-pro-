from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, require_staff_or_admin
from app.core.exceptions import BadRequestException, ConflictException
from app.models import Category, Product, User
from app.repositories import BaseRepository
from app.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    MessageResponse,
)

router = APIRouter()


@router.get("", response_model=list[CategoryResponse])
async def list_categories(
    session: AsyncSession = Depends(get_db),
):
    repo = BaseRepository(Category, session)
    items, _ = await repo.get_list(limit=1000, filters={"is_active": True})
    return [CategoryResponse.model_validate(c) for c in items]


@router.get("/all", response_model=list[CategoryResponse])
async def list_all_categories(
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    repo = BaseRepository(Category, session)
    items, _ = await repo.get_list(limit=1000)
    return [CategoryResponse.model_validate(c) for c in items]


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(category_id: int, session: AsyncSession = Depends(get_db)):
    repo = BaseRepository(Category, session)
    category = await repo.get(category_id)
    if category is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Category", category_id)
    return CategoryResponse.model_validate(category)


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    body: CategoryCreate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    from slugify import slugify

    repo = BaseRepository(Category, session)
    slug = slugify(body.name)
    existing = await repo.get_by(slug=slug)
    if existing:
        raise ConflictException(f"Category with slug '{slug}' already exists")

    category = await repo.create(
        name=body.name,
        slug=slug,
        description=body.description,
        is_active=body.is_active,
    )
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="category.created",
        entity_type="category",
        entity_id=category.id,
        details={"name": body.name, "slug": slug},
    )

    return CategoryResponse.model_validate(category)


@router.patch("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    body: CategoryUpdate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    from slugify import slugify

    repo = BaseRepository(Category, session)
    updates = body.model_dump(exclude_none=True)
    if "name" in updates:
        new_slug = slugify(updates["name"])
        existing = await repo.get_by(slug=new_slug)
        if existing and existing.id != category_id:
            raise ConflictException(f"Category with slug '{new_slug}' already exists")
        updates["slug"] = new_slug
    category = await repo.update(category_id, **updates)
    if category is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Category", category_id)
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="category.updated",
        entity_type="category",
        entity_id=category_id,
        details={k: str(v) for k, v in updates.items()},
    )

    return CategoryResponse.model_validate(category)


@router.delete("/{category_id}", response_model=MessageResponse)
async def delete_category(
    category_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    product_count = await session.scalar(
        select(Product.id).where(Product.category_id == category_id).limit(1)
    )
    if product_count is not None:
        raise BadRequestException("Cannot delete category that has products")

    repo = BaseRepository(Category, session)
    deleted = await repo.delete(category_id)
    if not deleted:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Category", category_id)
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="category.deleted",
        entity_type="category",
        entity_id=category_id,
    )

    return MessageResponse(message="Category deleted")
