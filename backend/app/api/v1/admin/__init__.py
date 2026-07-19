import os
import sys
import time

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_db, require_admin
from app.models import Auction, AuditLog, Bid, Category, Order, Product, User
from app.repositories import BaseRepository
from app.schemas import AuditLogResponse, PaginatedResponse

router = APIRouter()
_start_time = time.time()


@router.get("/devops")
async def devops_info(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if admin.email != "mithra@gmail.com":
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")
    db_ok = False
    try:
        await session.execute(select(func.count(User.id)))
        db_ok = True
    except Exception:
        db_ok = False

    s3_ok = False
    s3_bucket = settings.s3_bucket
    s3_region = settings.s3_region
    if settings.s3_access_key_id and settings.s3_secret_access_key and s3_bucket:
        try:
            import boto3
            c = boto3.client("s3",
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key,
                region_name=s3_region,
            )
            c.head_bucket(Bucket=s3_bucket)
            s3_ok = True
        except Exception:
            s3_ok = False

    user_count = (await session.execute(select(func.count(User.id)))).scalar() or 0
    admin_count = (await session.execute(
        select(func.count(User.id)).where(User.role == "ADMIN")
    )).scalar() or 0
    product_count = (await session.execute(select(func.count(Product.id)))).scalar() or 0
    auction_count = (await session.execute(select(func.count(Auction.id)))).scalar() or 0
    live_count = (await session.execute(
        select(func.count(Auction.id)).where(Auction.status == "LIVE")
    )).scalar() or 0
    bid_count = (await session.execute(select(func.count(Bid.id)))).scalar() or 0
    order_count = (await session.execute(select(func.count(Order.id)))).scalar() or 0
    revenue = (await session.execute(
        select(func.coalesce(func.sum(Order.total), 0)).where(Order.status.in_(["PAID", "COMPLETED"]))
    )).scalar() or 0

    return {
        "system": {
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "debug": settings.DEBUG,
            "python_version": sys.version.split()[0],
            "uptime_seconds": int(time.time() - _start_time),
        },
        "infrastructure": {
            "database": {"connected": db_ok, "type": "PostgreSQL"},
            "s3": {"connected": s3_ok, "bucket": s3_bucket, "region": s3_region},
            "stripe": {"configured": bool(settings.STRIPE_SECRET_KEY)},
            "email": {"configured": bool(settings.SMTP_HOST and settings.SMTP_USER)},
        },
        "stats": {
            "users": user_count,
            "admins": admin_count,
            "products": product_count,
            "auctions": auction_count,
            "live_auctions": live_count,
            "bids": bid_count,
            "orders": order_count,
            "revenue_cents": revenue,
        },
    }


@router.get("/stats")
async def admin_stats(
    session: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    user_count = (await session.execute(select(func.count(User.id)))).scalar() or 0
    active_users = (await session.execute(
        select(func.count(User.id)).where(User.is_active.is_(True))
    )).scalar() or 0
    verified_users = (await session.execute(
        select(func.count(User.id)).where(User.is_verified.is_(True))
    )).scalar() or 0
    product_count = (await session.execute(select(func.count(Product.id)))).scalar() or 0
    category_count = (await session.execute(select(func.count(Category.id)))).scalar() or 0
    auction_count = (await session.execute(select(func.count(Auction.id)))).scalar() or 0
    live_count = (await session.execute(
        select(func.count(Auction.id)).where(Auction.status == "LIVE")
    )).scalar() or 0
    completed_auctions = (await session.execute(
        select(func.count(Auction.id)).where(Auction.status.in_(["SOLD", "UNSOLD"]))
    )).scalar() or 0
    bid_count = (await session.execute(select(func.count(Bid.id)))).scalar() or 0
    order_count = (await session.execute(select(func.count(Order.id)))).scalar() or 0
    pending_orders = (await session.execute(
        select(func.count(Order.id)).where(Order.status == "PAYMENT_PENDING")
    )).scalar() or 0
    revenue = (await session.execute(
        select(func.coalesce(func.sum(Order.total), 0)).where(Order.status.in_(["PAID", "COMPLETED"]))
    )).scalar() or 0

    return {
        "users": user_count,
        "active_users": active_users,
        "verified_users": verified_users,
        "products": product_count,
        "categories": category_count,
        "auctions": auction_count,
        "live_auctions": live_count,
        "completed_auctions": completed_auctions,
        "bids": bid_count,
        "orders": order_count,
        "pending_orders": pending_orders,
        "revenue_cents": revenue,
    }


@router.get("/audit-logs", response_model=PaginatedResponse[AuditLogResponse])
async def list_audit_logs(
    page: int = 1,
    page_size: int = 20,
    actor_id: int | None = None,
    action: str | None = None,
    entity_type: str | None = None,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    query = select(AuditLog).order_by(AuditLog.created_at.desc())
    count_query = select(func.count(AuditLog.id))

    if actor_id is not None:
        query = query.where(AuditLog.actor_user_id == actor_id)
        count_query = count_query.where(AuditLog.actor_user_id == actor_id)
    if action is not None:
        query = query.where(AuditLog.action == action)
        count_query = count_query.where(AuditLog.action == action)
    if entity_type is not None:
        query = query.where(AuditLog.entity_type == entity_type)
        count_query = count_query.where(AuditLog.entity_type == entity_type)

    total = (await session.execute(count_query)).scalar() or 0
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await session.execute(query)
    logs = result.scalars().all()

    return PaginatedResponse(
        items=[AuditLogResponse.model_validate(log) for log in logs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


# --- Audit Logging Utility ---

async def log_audit(
    session: AsyncSession,
    actor_user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: str | int | None = None,
    details: dict | None = None,
) -> AuditLog:
    repo = BaseRepository(AuditLog, session)
    audit = await repo.create(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details,
    )
    await session.flush()
    return audit
