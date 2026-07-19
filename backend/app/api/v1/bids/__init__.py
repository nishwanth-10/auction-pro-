from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_current_user, get_db, require_staff_or_admin
from app.models import Auction, Bid, Product, ProductImage, User
from app.repositories import BaseRepository
from app.schemas import AuctionResponse, BidResponse, MessageResponse, PaginatedResponse

router = APIRouter()


class AdminBidResponse(BaseModel):
    id: int
    auction_id: int
    user_id: int
    amount: int
    created_at: datetime
    user_email: str | None = None
    user_name: str | None = None
    auction_title: str | None = None

    model_config = {"from_attributes": True}


@router.get("/admin", response_model=PaginatedResponse[AdminBidResponse])
async def list_all_bids(
    page: int = 1,
    page_size: int = 20,
    search: str | None = Query(None, description="Search by user email, name, or auction title"),
    auction_id: int | None = None,
    user_id: int | None = None,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    query = select(Bid).options(
        selectinload(Bid.auction).selectinload(Auction.product),
        selectinload(Bid.user),
    )
    count_query = select(func.count(Bid.id))

    if auction_id is not None:
        query = query.where(Bid.auction_id == auction_id)
        count_query = count_query.where(Bid.auction_id == auction_id)
    if user_id is not None:
        query = query.where(Bid.user_id == user_id)
        count_query = count_query.where(Bid.user_id == user_id)
    if search:
        search_filter = or_(
            Bid.user.has(User.email.ilike(f"%{search}%")),
            Bid.user.has(User.first_name.ilike(f"%{search}%")),
            Bid.user.has(User.last_name.ilike(f"%{search}%")),
            Bid.auction.has(Auction.product.has(Product.title.ilike(f"%{search}%"))),
        )
        query = query.filter(search_filter)
        count_query = count_query.filter(search_filter)

    query = query.order_by(Bid.created_at.desc()).offset((page - 1) * page_size).limit(page_size)

    total = (await session.execute(count_query)).scalar() or 0
    result = await session.execute(query)
    bids = result.scalars().all()

    items = []
    for b in bids:
        items.append(AdminBidResponse(
            id=b.id,
            auction_id=b.auction_id,
            user_id=b.user_id,
            amount=b.amount,
            created_at=b.created_at,
            user_email=b.user.email if b.user else None,
            user_name=f"{b.user.first_name} {b.user.last_name}" if b.user else None,
            auction_title=b.auction.product.title if b.auction and b.auction.product else None,
        ))

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


@router.get("", response_model=PaginatedResponse[BidResponse])
async def list_my_bids(
    page: int = 1,
    page_size: int = 20,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = (
        select(Bid)
        .where(Bid.user_id == user.id)
        .order_by(Bid.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    count_query = select(func.count(Bid.id)).where(Bid.user_id == user.id)

    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0
    result = await session.execute(query)
    bids = result.scalars().all()

    return PaginatedResponse(
        items=[BidResponse.model_validate(b) for b in bids],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


@router.get("/auction/{auction_id}", response_model=list[BidResponse])
async def list_auction_bids(
    auction_id: int,
    session: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Bid)
        .where(Bid.auction_id == auction_id)
        .order_by(Bid.created_at.desc())
    )
    result = await session.execute(stmt)
    bids = result.scalars().all()
    return [BidResponse.model_validate(b) for b in bids]


@router.get("/my-auctions", response_model=list[AuctionResponse])
async def my_bid_auctions(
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


@router.delete("/{bid_id}", response_model=MessageResponse)
async def delete_bid(
    bid_id: int,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    repo = BaseRepository(Bid, session)
    deleted = await repo.delete(bid_id)
    if not deleted:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Bid", bid_id)
    await session.commit()
    return MessageResponse(message="Bid deleted")
