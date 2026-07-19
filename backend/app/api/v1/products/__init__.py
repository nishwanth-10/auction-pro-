from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_db, require_staff_or_admin
from app.core.exceptions import BadRequestException
from app.models import Category, Product, ProductImage, User
from app.repositories import BaseRepository
from app.schemas import (
    MessageResponse,
    PaginatedResponse,
    ProductCreate,
    ProductImageResponse,
    ProductResponse,
    ProductUpdate,
)

router = APIRouter()


@router.get("/by-slug/{slug}", response_model=ProductResponse)
async def get_product_by_slug(slug: str, session: AsyncSession = Depends(get_db)):
    stmt = (
        select(Product)
        .options(selectinload(Product.images), selectinload(Product.category))
        .where(Product.slug == slug)
    )
    result = await session.execute(stmt)
    product = result.scalar_one_or_none()
    if product is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Product", slug)
    return ProductResponse.model_validate(product)


@router.get("", response_model=PaginatedResponse[ProductResponse])
async def list_products(
    page: int = 1,
    page_size: int = 20,
    category_id: int | None = None,
    search: str | None = None,
    session: AsyncSession = Depends(get_db),
):
    from sqlalchemy import or_

    repo = BaseRepository(Product, session)
    filters: dict = {}
    if category_id is not None:
        filters["category_id"] = category_id
    search_filter = None
    if search:
        search_filter = or_(
            Product.title.ilike(f"%{search}%"),
            Product.description.ilike(f"%{search}%"),
            Product.sku.ilike(f"%{search}%"),
        )
    extra_filters = [search_filter] if search_filter else None
    items, total = await repo.get_list(
        skip=(page - 1) * page_size,
        limit=page_size,
        filters=filters,
        extra_filters=extra_filters,
    )
    result = []
    for product in items:
        if product.category_id:
            cat_result = await session.execute(select(Category).where(Category.id == product.category_id))
            product.category = cat_result.scalar_one_or_none()
        result.append(ProductResponse.model_validate(product))
    return PaginatedResponse(
        items=result,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size),
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, session: AsyncSession = Depends(get_db)):
    stmt = (
        select(Product)
        .options(selectinload(Product.images), selectinload(Product.category))
        .where(Product.id == product_id)
    )
    result = await session.execute(stmt)
    product = result.scalar_one_or_none()
    if product is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Product", product_id)
    return ProductResponse.model_validate(product)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    body: ProductCreate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    from slugify import slugify

    if body.category_id is not None:
        cat = await session.get(Category, body.category_id)
        if cat is None:
            raise BadRequestException(f"Category with id {body.category_id} not found")

    repo = BaseRepository(Product, session)
    product = await repo.create(
        title=body.title,
        slug=slugify(body.title),
        description=body.description,
        condition=body.condition,
        category_id=body.category_id,
        sku=body.sku,
        retail_price=body.retail_price,
    )
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="product.created",
        entity_type="product",
        entity_id=product.id,
        details={"title": body.title},
    )

    result = await session.execute(
        select(Product).options(selectinload(Product.category)).where(Product.id == product.id)
    )
    return ProductResponse.model_validate(result.scalar_one())


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    body: ProductUpdate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    from slugify import slugify

    if body.category_id is not None:
        cat = await session.get(Category, body.category_id)
        if cat is None:
            raise BadRequestException(f"Category with id {body.category_id} not found")

    repo = BaseRepository(Product, session)
    updates = body.model_dump(exclude_none=True)
    if "title" in updates:
        updates["slug"] = slugify(updates["title"])
    product = await repo.update(product_id, **updates)
    if product is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Product", product_id)
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="product.updated",
        entity_type="product",
        entity_id=product_id,
        details={k: str(v) for k, v in updates.items() if k != "slug"},
    )

    stmt = (
        select(Product)
        .options(selectinload(Product.images), selectinload(Product.category))
        .where(Product.id == product_id)
    )
    result = await session.execute(stmt)
    return ProductResponse.model_validate(result.scalar_one())


@router.delete("/{product_id}", response_model=MessageResponse)
async def delete_product(
    product_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    repo = BaseRepository(Product, session)
    product = await repo.get(product_id)
    if product is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Product", product_id)

    title = product.title
    await repo.delete(product_id)
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="product.deleted",
        entity_type="product",
        entity_id=product_id,
        details={"title": title},
    )

    return MessageResponse(message="Product deleted")


@router.post("/{product_id}/images", response_model=ProductImageResponse, status_code=status.HTTP_201_CREATED)
async def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    product = await session.get(Product, product_id)
    if product is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Product", product_id)

    data = await file.read()

    from app.services.storage import storage_service

    try:
        storage_key, url, _ = storage_service.upload(data, product_id)
    except ValueError as e:
        raise BadRequestException(str(e))

    repo = BaseRepository(ProductImage, session)
    existing = await session.execute(
        select(ProductImage)
        .where(ProductImage.product_id == product_id)
        .order_by(ProductImage.sort_order.desc())
    )
    top = existing.scalars().first()
    sort_order = (top.sort_order + 1) if top else 0

    image = await repo.create(
        product_id=product_id,
        storage_key=storage_key,
        url=url,
        sort_order=sort_order,
    )

    try:
        await session.commit()
    except Exception:
        await session.rollback()
        storage_service.delete(storage_key)
        raise

    from app.api.v1.admin import log_audit

    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="product.image.uploaded",
        entity_type="product_image",
        entity_id=image.id,
        details={"product_id": product_id, "storage_key": storage_key},
    )

    return ProductImageResponse.model_validate(image)


@router.delete("/{product_id}/images/{image_id}", response_model=MessageResponse)
async def delete_product_image(
    product_id: int,
    image_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    repo = BaseRepository(ProductImage, session)
    image = await repo.get(image_id)
    if image is None or image.product_id != product_id:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("ProductImage", image_id)

    from app.services.storage import storage_service

    storage_service.delete(image.storage_key)

    await repo.delete(image_id)
    await session.commit()

    from app.api.v1.admin import log_audit

    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="product.image.deleted",
        entity_type="product_image",
        entity_id=image_id,
        details={"product_id": product_id, "storage_key": image.storage_key},
    )

    return MessageResponse(message="Image deleted")
