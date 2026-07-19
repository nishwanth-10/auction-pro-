from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import delete as sa_delete
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_current_user, get_db, require_staff_or_admin
from app.core.redis import check_bid_rate
from app.models import Auction, AuctionStatus, Bid, Product, User, Watchlist
from app.repositories import BaseRepository
from app.schemas import (
    AuctionCreate,
    AuctionResponse,
    AuctionUpdate,
    BidResponse,
    MessageResponse,
    PaginatedResponse,
    PlaceBidRequest,
)
from app.websocket.manager import manager

AUTO_EXTEND_MINUTES = 5
BID_RATE_LIMIT = 10
BID_RATE_WINDOW = 60

router = APIRouter()


async def _load_auction(session: AsyncSession, auction_id: int) -> Auction | None:
    stmt = (
        select(Auction)
        .options(
            selectinload(Auction.product).selectinload(Product.images),
            selectinload(Auction.product).selectinload(Product.category),
            selectinload(Auction.bids),
        )
        .where(Auction.id == auction_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def _load_auction_for_update(session: AsyncSession, auction_id: int) -> Auction | None:
    stmt = (
        select(Auction)
        .options(selectinload(Auction.bids))
        .where(Auction.id == auction_id)
        .with_for_update()
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


def _check_auto_extend(auction: Auction) -> bool:
    now = datetime.now(timezone.utc)
    if auction.status == AuctionStatus.LIVE and auction.end_time - now < timedelta(minutes=AUTO_EXTEND_MINUTES):
        auction.end_time = now + timedelta(minutes=AUTO_EXTEND_MINUTES)
        return True
    return False


@router.get("", response_model=PaginatedResponse[AuctionResponse])
async def list_auctions(
    page: int = 1,
    page_size: int = 20,
    status_filter: str | None = None,
    session: AsyncSession = Depends(get_db),
):
    query = select(Auction).options(
        selectinload(Auction.product).selectinload(Product.images),
    )
    count_query = select(func.count(Auction.id))
    if status_filter:
        query = query.where(Auction.status == status_filter)
        count_query = count_query.where(Auction.status == status_filter)
    query = query.order_by(Auction.created_at.desc()).offset((page - 1) * page_size).limit(page_size)

    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0
    result = await session.execute(query)
    auctions = result.scalars().all()

    items = []
    for a in auctions:
        resp = AuctionResponse.model_validate(a)
        # get bid count
        bc = await session.execute(select(func.count(Bid.id)).where(Bid.auction_id == a.id))
        resp.bid_count = bc.scalar() or 0
        items.append(resp)

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


@router.get("/my-bids", response_model=list[AuctionResponse])
async def my_bids(
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = (
        select(Auction)
        .options(
            selectinload(Auction.product).selectinload(Product.images),
            selectinload(Auction.product).selectinload(Product.category),
            selectinload(Auction.bids),
        )
        .join(Bid, Bid.auction_id == Auction.id)
        .where(Bid.user_id == user.id)
        .distinct()
        .order_by(Auction.created_at.desc())
    )
    result = await session.execute(stmt)
    auctions = result.scalars().all()
    return [AuctionResponse.model_validate(a) for a in auctions]


@router.get("/watchlist", response_model=list[AuctionResponse])
async def my_watchlist(
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = (
        select(Auction)
        .options(
            selectinload(Auction.product).selectinload(Product.images),
            selectinload(Auction.product).selectinload(Product.category),
            selectinload(Auction.bids),
        )
        .join(Watchlist, Watchlist.auction_id == Auction.id)
        .where(Watchlist.user_id == user.id)
        .order_by(Auction.created_at.desc())
    )
    result = await session.execute(stmt)
    auctions = result.scalars().all()
    return [AuctionResponse.model_validate(a) for a in auctions]


@router.get("/{auction_id}", response_model=AuctionResponse)
async def get_auction(auction_id: int, session: AsyncSession = Depends(get_db)):
    auction = await _load_auction(session, auction_id)
    if auction is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Auction", auction_id)
    resp = AuctionResponse.model_validate(auction)
    bc = await session.execute(select(func.count(Bid.id)).where(Bid.auction_id == auction.id))
    resp.bid_count = bc.scalar() or 0
    return resp


@router.post("", response_model=AuctionResponse, status_code=status.HTTP_201_CREATED)
async def create_auction(
    body: AuctionCreate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    if body.end_time <= body.start_time:
        from app.core.exceptions import BadRequestException
        raise BadRequestException("end_time must be after start_time")

    overlap = await session.execute(
        select(Auction.id).where(
            Auction.product_id == body.product_id,
            Auction.status.in_([AuctionStatus.LIVE, AuctionStatus.SCHEDULED, AuctionStatus.DRAFT]),
            Auction.start_time < body.end_time,
            Auction.end_time > body.start_time,
        ).limit(1)
    )
    if overlap.scalar_one_or_none() is not None:
        from app.core.exceptions import ConflictException
        raise ConflictException("This product already has an active or scheduled auction in the same time period")

    repo = BaseRepository(Auction, session)
    auction = await repo.create(
        product_id=body.product_id,
        start_time=body.start_time,
        end_time=body.end_time,
        starting_price=body.starting_price,
        current_price=body.starting_price,
        bid_increment=body.bid_increment,
        reserve_price=body.reserve_price,
        status=AuctionStatus.DRAFT,
    )
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="auction.created",
        entity_type="auction",
        entity_id=auction.id,
        details={"product_id": body.product_id},
    )

    loaded = await _load_auction(session, auction.id)
    return AuctionResponse.model_validate(loaded)


@router.patch("/{auction_id}", response_model=AuctionResponse)
async def update_auction(
    auction_id: int,
    body: AuctionUpdate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    repo = BaseRepository(Auction, session)
    updates = body.model_dump(exclude_none=True)

    if updates.get("status"):
        from app.core.exceptions import BadRequestException
        raise BadRequestException("Use /start, /end, /cancel endpoints for status changes")

    if "start_time" in updates and "end_time" in updates:
        if updates["end_time"] <= updates["start_time"]:
            raise BadRequestException("end_time must be after start_time")
    elif "start_time" in updates:
        auction = await repo.get(auction_id)
        if auction and updates["start_time"] >= auction.end_time:
            raise BadRequestException("end_time must be after start_time")
    elif "end_time" in updates:
        auction = await repo.get(auction_id)
        if auction and updates["end_time"] <= auction.start_time:
            raise BadRequestException("end_time must be after start_time")

    auction = await repo.update(auction_id, **updates)
    if auction is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Auction", auction_id)
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="auction.updated",
        entity_type="auction",
        entity_id=auction_id,
        details={k: str(v) for k, v in body.model_dump(exclude_none=True).items()},
    )

    loaded = await _load_auction(session, auction_id)
    return AuctionResponse.model_validate(loaded)


@router.post("/{auction_id}/start", response_model=AuctionResponse)
async def start_auction(
    auction_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    auction = await _load_auction(session, auction_id)
    if auction is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Auction", auction_id)
    old_status = auction.status.value
    if auction.status not in (AuctionStatus.DRAFT, AuctionStatus.SCHEDULED):
        from app.core.exceptions import BadRequestException
        raise BadRequestException(f"Cannot start auction with status {auction.status}")
    now = datetime.now(timezone.utc)
    if auction.start_time > now:
        auction.status = AuctionStatus.SCHEDULED
    else:
        auction.status = AuctionStatus.LIVE
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="auction.status_changed",
        entity_type="auction",
        entity_id=auction_id,
        details={"old_status": old_status, "new_status": auction.status.value},
    )

    loaded = await _load_auction(session, auction_id)
    await manager.broadcast(str(auction_id), {
        "type": "auction_status",
        "auction_id": auction_id,
        "status": auction.status.value,
    })
    return AuctionResponse.model_validate(loaded)


@router.post("/{auction_id}/end", response_model=AuctionResponse)
async def end_auction(
    auction_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    auction = await _load_auction(session, auction_id)
    if auction is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Auction", auction_id)
    old_status = auction.status.value
    if auction.status != AuctionStatus.LIVE:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(f"Cannot end auction with status {auction.status}")
    auction.status = AuctionStatus.ENDED

    bids_stmt = select(Bid).where(Bid.auction_id == auction_id).order_by(Bid.amount.desc()).limit(1)
    top_bid_result = await session.execute(bids_stmt)
    top_bid = top_bid_result.scalar_one_or_none()
    if top_bid is not None:
        if auction.reserve_price is None or top_bid.amount >= auction.reserve_price:
            auction.status = AuctionStatus.SOLD
            auction.winner_user_id = top_bid.user_id
        else:
            auction.status = AuctionStatus.UNSOLD
    else:
        auction.status = AuctionStatus.UNSOLD

    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="auction.status_changed",
        entity_type="auction",
        entity_id=auction_id,
        details={"old_status": old_status, "new_status": auction.status.value},
    )

    loaded = await _load_auction(session, auction_id)
    await manager.broadcast(str(auction_id), {
        "type": "auction_status",
        "auction_id": auction_id,
        "status": auction.status.value if hasattr(auction.status, 'value') else auction.status,
    })
    return AuctionResponse.model_validate(loaded)


@router.post("/{auction_id}/cancel", response_model=AuctionResponse)
async def cancel_auction(
    auction_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    auction = await _load_auction(session, auction_id)
    if auction is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Auction", auction_id)
    if auction.status not in (AuctionStatus.DRAFT, AuctionStatus.SCHEDULED, AuctionStatus.LIVE):
        from app.core.exceptions import BadRequestException
        raise BadRequestException(f"Cannot cancel auction with status {auction.status.value}")
    old_status = auction.status.value
    auction.status = AuctionStatus.CANCELLED
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="auction.status_changed",
        entity_type="auction",
        entity_id=auction_id,
        details={"old_status": old_status, "new_status": "CANCELLED"},
    )

    loaded = await _load_auction(session, auction_id)
    await manager.broadcast(str(auction_id), {
        "type": "auction_status",
        "auction_id": auction_id,
        "status": "CANCELLED",
    })
    return AuctionResponse.model_validate(loaded)


@router.post("/{auction_id}/bid", response_model=BidResponse, status_code=status.HTTP_201_CREATED)
async def place_bid(
    auction_id: int,
    body: PlaceBidRequest,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    auction = await _load_auction_for_update(session, auction_id)
    if auction is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Auction", auction_id)

    allowed, retry_after = await check_bid_rate(user.id, BID_RATE_LIMIT, BID_RATE_WINDOW)
    if not allowed:
        return JSONResponse(
            status_code=429,
            content={"detail": f"Bid rate limit exceeded. Max {BID_RATE_LIMIT} bids per {BID_RATE_WINDOW}s."},
            headers={"Retry-After": str(retry_after)} if retry_after else None,
        )

    if auction.status != AuctionStatus.LIVE:
        from app.core.exceptions import BadRequestException
        raise BadRequestException("Auction is not accepting bids")

    now = datetime.now(timezone.utc)
    if now < auction.start_time or now > auction.end_time:
        from app.core.exceptions import BadRequestException
        raise BadRequestException("Auction is not currently active")

    min_allowed = auction.current_price + auction.bid_increment
    if body.amount < min_allowed:
        from app.core.exceptions import BadRequestException
        msg = (
            f"Bid must be at least {min_allowed}c "
            f"(current {auction.current_price}c + increment {auction.bid_increment}c)"
        )
        raise BadRequestException(msg)

    # check for existing highest bid
    highest_bid_stmt = select(Bid).where(Bid.auction_id == auction_id).order_by(Bid.amount.desc()).limit(1)
    highest_result = await session.execute(highest_bid_stmt)
    highest_bid = highest_result.scalar_one_or_none()
    if highest_bid is not None and body.amount <= highest_bid.amount:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(f"Bid must exceed the current highest bid of {highest_bid.amount} cents")

    repo = BaseRepository(Bid, session)
    bid = await repo.create(
        auction_id=auction_id,
        user_id=user.id,
        amount=body.amount,
    )
    auction.current_price = body.amount
    extended = _check_auto_extend(auction)
    await session.commit()

    room = str(auction_id)
    bid_count = await session.scalar(select(func.count(Bid.id)).where(Bid.auction_id == auction_id))
    await manager.broadcast(room, {
        "type": "bid_accepted",
        "auction_id": auction_id,
        "bid": {
            "id": bid.id,
            "user_id": bid.user_id,
            "amount": bid.amount,
            "created_at": bid.created_at.isoformat(),
        },
        "current_price": auction.current_price,
        "end_time": auction.end_time.isoformat(),
        "extended": extended,
        "bid_count": bid_count or 0,
    })

    if highest_bid is not None and highest_bid.user_id != user.id:
        await manager.broadcast(f"user:{highest_bid.user_id}", {
            "type": "outbid",
            "auction_id": auction_id,
            "new_high_bidder": user.id,
            "new_amount": body.amount,
        })
        try:
            from app.services.notification import notify_outbid
            previous_bidder = await session.get(User, highest_bid.user_id)
            product = await session.get(Product, auction.product_id)
            if previous_bidder and product:
                await notify_outbid(
                    session=session,
                    user_id=previous_bidder.id,
                    email=previous_bidder.email,
                    auction_id=auction_id,
                    auction_title=product.title,
                    new_amount=body.amount,
                    user_name=previous_bidder.first_name,
                )
        except Exception:
            pass

    return BidResponse.model_validate(bid)


@router.post("/{auction_id}/watch", response_model=MessageResponse)
async def toggle_watch(
    auction_id: int,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    existing = await session.execute(
        select(Watchlist).where(Watchlist.user_id == user.id, Watchlist.auction_id == auction_id)
    )
    watch = existing.scalar_one_or_none()
    if watch:
        await session.execute(
            sa_delete(Watchlist).where(Watchlist.user_id == user.id, Watchlist.auction_id == auction_id)
        )
        await session.commit()
        return MessageResponse(message="Removed from watchlist")
    repo = BaseRepository(Watchlist, session)
    await repo.create(user_id=user.id, auction_id=auction_id)
    await session.commit()
    return MessageResponse(message="Added to watchlist")


@router.delete("/{auction_id}", response_model=MessageResponse)
async def delete_auction(
    auction_id: int,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    repo = BaseRepository(Auction, session)
    deleted = await repo.delete(auction_id)
    if not deleted:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Auction", auction_id)
    await session.commit()
    return MessageResponse(message="Auction deleted")
