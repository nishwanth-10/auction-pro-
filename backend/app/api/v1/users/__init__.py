from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, require_admin
from app.core.security import hash_password
from app.models import User, UserRole
from app.repositories import BaseRepository
from app.schemas import AdminUserCreateRequest, AdminUserUpdateRequest, PaginatedResponse, UserResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[UserResponse])
async def list_users(
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
    is_verified: bool | None = None,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    repo = BaseRepository(User, session)
    filters: dict = {}
    if role is not None:
        filters["role"] = role
    if is_active is not None:
        filters["is_active"] = is_active
    if is_verified is not None:
        filters["is_verified"] = is_verified

    items, total = await repo.get_list(skip=(page - 1) * page_size, limit=page_size, filters=filters)

    if search:
        stmt = select(User)
        count_stmt = select(User.id)
        if filters:
            for key, value in filters.items():
                if value is not None:
                    stmt = stmt.filter(getattr(User, key) == value)
                    count_stmt = count_stmt.filter(getattr(User, key) == value)
        search_filter = or_(
            User.email.ilike(f"%{search}%"),
            User.first_name.ilike(f"%{search}%"),
            User.last_name.ilike(f"%{search}%"),
        )
        stmt = stmt.filter(search_filter)
        count_stmt = count_stmt.filter(search_filter)
        stmt = stmt.order_by(User.id.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await session.execute(stmt)
        items = list(result.scalars().all())
        total_result = await session.execute(select(func.count(count_stmt)))
        total = total_result.scalar() or 0

    return PaginatedResponse(
        items=[UserResponse.model_validate(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size),
    )


@router.post("", response_model=UserResponse, status_code=201)
async def admin_create_user(
    body: AdminUserCreateRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    from app.core.exceptions import ConflictException

    repo = BaseRepository(User, session)
    existing = await repo.get_by(email=body.email)
    if existing:
        raise ConflictException("Email is already registered")

    try:
        new_role = UserRole(body.role)
    except ValueError:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(f"Invalid role: {body.role}")

    user = await repo.create(
        email=body.email,
        password_hash=hash_password(body.password),
        first_name=body.first_name,
        last_name=body.last_name,
        role=new_role,
        is_active=body.is_active,
        is_verified=body.is_verified,
    )
    await session.commit()

    from app.api.v1.admin import log_audit

    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="user.created",
        entity_type="user",
        entity_id=user.id,
        details={"email": body.email, "role": body.role},
    )

    return UserResponse.model_validate(user)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    repo = BaseRepository(User, session)
    user = await repo.get(user_id)
    if user is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("User", user_id)
    return UserResponse.model_validate(user)


@router.patch("/{user_id}", response_model=UserResponse)
async def admin_update_user(
    user_id: int,
    body: AdminUserUpdateRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    from app.core.exceptions import BadRequestException, NotFoundException

    repo = BaseRepository(User, session)
    user = await repo.get(user_id)
    if user is None:
        raise NotFoundException("User", user_id)

    if admin.id == user_id and body.is_active is False:
        raise BadRequestException("Cannot deactivate yourself")

    updates = body.model_dump(exclude_none=True)

    if "role" in updates:
        try:
            new_role = UserRole(updates["role"])
        except ValueError:
            raise BadRequestException(f"Invalid role: {updates['role']}")
        if admin.id == user_id and new_role != UserRole.ADMIN:
            admin_count = await session.execute(
                select(func.count(User.id)).where(User.role == UserRole.ADMIN)
            )
            if admin_count.scalar() <= 1:
                raise BadRequestException("Cannot remove the last admin")
        updates["role"] = new_role

    if "is_active" in updates:
        if updates["is_active"] is False:
            admin_count = await session.execute(
                select(func.count(User.id)).where(User.role == UserRole.ADMIN, User.is_active.is_(True))
            )
            if admin_count.scalar() <= 1 and user.role == UserRole.ADMIN:
                raise BadRequestException("Cannot deactivate the last active admin")

    user = await repo.update(user_id, **updates)
    await session.commit()

    from app.api.v1.admin import log_audit

    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="user.updated",
        entity_type="user",
        entity_id=user_id,
        details={k: str(v) for k, v in updates.items() if k in ("role", "is_active", "is_verified")},
    )

    return UserResponse.model_validate(user)


@router.delete("/{user_id}", status_code=204)
async def admin_delete_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    from app.core.exceptions import BadRequestException, NotFoundException

    if admin.id == user_id:
        raise BadRequestException("Cannot delete yourself")

    repo = BaseRepository(User, session)
    user = await repo.get(user_id)
    if user is None:
        raise NotFoundException("User", user_id)

    if user.role == UserRole.ADMIN:
        admin_count = await session.execute(
            select(func.count(User.id)).where(User.role == UserRole.ADMIN)
        )
        if admin_count.scalar() <= 1:
            raise BadRequestException("Cannot delete the last admin")

    await repo.delete(user_id)
    await session.commit()

    from app.api.v1.admin import log_audit

    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="user.deleted",
        entity_type="user",
        entity_id=user_id,
        details={"email": user.email},
    )
