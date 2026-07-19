from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.models import Notification, User
from app.repositories import BaseRepository
from app.schemas import MessageResponse, PaginatedResponse


class NotificationResponse(BaseModel):
    id: int
    user_id: int
    type: str
    title: str
    message: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


router = APIRouter()


@router.get("", response_model=PaginatedResponse[NotificationResponse])
async def list_notifications(
    page: int = 1,
    page_size: int = 20,
    unread_only: bool = False,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Notification).where(Notification.user_id == user.id)
    count_query = select(func.count(Notification.id)).where(Notification.user_id == user.id)
    if unread_only:
        query = query.where(Notification.is_read.is_(False))
        count_query = count_query.where(Notification.is_read.is_(False))
    query = query.order_by(Notification.created_at.desc()).offset((page - 1) * page_size).limit(page_size)

    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0
    result = await session.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=[NotificationResponse.model_validate(n) for n in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


@router.get("/unread-count", response_model=dict)
async def unread_count(
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    total = await session.scalar(
        select(func.count(Notification.id))
        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
    )
    return {"unread_count": total or 0}


@router.patch("/{notification_id}/read", response_model=MessageResponse)
async def mark_as_read(
    notification_id: int,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = BaseRepository(Notification, session)
    notification = await repo.get(notification_id)
    if notification is None or notification.user_id != user.id:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Notification", notification_id)
    notification.is_read = True
    await session.commit()
    return MessageResponse(message="Notification marked as read")


@router.patch("/read-all", response_model=MessageResponse)
async def mark_all_as_read(
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from sqlalchemy import update
    await session.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    await session.commit()
    return MessageResponse(message="All notifications marked as read")


@router.delete("/{notification_id}", response_model=MessageResponse)
async def delete_notification(
    notification_id: int,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = BaseRepository(Notification, session)
    notification = await repo.get(notification_id)
    if notification is None or notification.user_id != user.id:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Notification", notification_id)
    await repo.delete(notification_id)
    await session.commit()
    return MessageResponse(message="Notification deleted")
