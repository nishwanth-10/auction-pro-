from fastapi import APIRouter, Depends, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models import SavedAddress, User
from app.repositories import BaseRepository
from app.schemas import MessageResponse, SavedAddressCreate, SavedAddressResponse, SavedAddressUpdate

router = APIRouter()


async def _clear_other_defaults(session: AsyncSession, user_id: int, exclude_id: int | None = None) -> None:
    stmt = select(SavedAddress).where(
        SavedAddress.user_id == user_id,
        SavedAddress.is_default == True,  # noqa: E712
    )
    if exclude_id is not None:
        stmt = stmt.where(SavedAddress.id != exclude_id)
    result = await session.execute(stmt)
    for a in result.scalars().all():
        a.is_default = False


@router.get("", response_model=list[SavedAddressResponse])
async def list_addresses(
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = (
        select(SavedAddress)
        .where(SavedAddress.user_id == user.id)
        .order_by(SavedAddress.is_default.desc(), SavedAddress.created_at.desc())
    )
    result = await session.execute(stmt)
    return [SavedAddressResponse.model_validate(a) for a in result.scalars().all()]


@router.post("", response_model=SavedAddressResponse, status_code=status.HTTP_201_CREATED)
async def create_address(
    body: SavedAddressCreate,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = BaseRepository(SavedAddress, session)
    if body.is_default:
        await _clear_other_defaults(session, user.id)

    addr = await repo.create(
        user_id=user.id,
        label=body.label,
        address_line_1=body.address_line_1,
        address_line_2=body.address_line_2,
        city=body.city,
        state=body.state,
        postal_code=body.postal_code,
        country=body.country,
        is_default=body.is_default,
    )
    await session.commit()
    return SavedAddressResponse.model_validate(addr)


@router.patch("/{address_id}", response_model=SavedAddressResponse)
async def update_address(
    address_id: int,
    body: SavedAddressUpdate,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = BaseRepository(SavedAddress, session)
    addr = await repo.get(address_id)
    if addr is None or addr.user_id != user.id:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("SavedAddress", address_id)

    updates = body.model_dump(exclude_none=True)
    if updates.get("is_default"):
        await _clear_other_defaults(session, user.id, exclude_id=address_id)

    for key, value in updates.items():
        setattr(addr, key, value)
    await session.commit()
    return SavedAddressResponse.model_validate(addr)


@router.delete("/{address_id}", response_model=MessageResponse)
async def delete_address(
    address_id: int,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = BaseRepository(SavedAddress, session)
    addr = await repo.get(address_id)
    if addr is None or addr.user_id != user.id:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("SavedAddress", address_id)
    await repo.delete(address_id)
    await session.commit()
    return MessageResponse(message="Address deleted")
