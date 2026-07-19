import asyncio
import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.session import async_session_factory
from app.models import Auction, AuctionStatus, Bid, FulfillmentType, Order, OrderStatus, Product, User
from app.repositories import BaseRepository
from app.websocket.manager import manager

logger = logging.getLogger("scheduler")

CHECK_INTERVAL_SECONDS = 30


async def _activate_scheduled_auctions(session: AsyncSession) -> int:
    now = func.now()
    stmt = (
        select(Auction)
        .where(Auction.status == AuctionStatus.SCHEDULED)
        .where(Auction.start_time <= now)
        .with_for_update(skip_locked=True)
    )
    result = await session.execute(stmt)
    auctions = list(result.scalars().all())

    for auction in auctions:
        auction.status = AuctionStatus.LIVE

    if auctions:
        await session.commit()
        for auction in auctions:
            try:
                await manager.broadcast(str(auction.id), {
                    "type": "auction_status",
                    "auction_id": auction.id,
                    "status": "LIVE",
                })
            except Exception:
                logger.exception("Failed to broadcast auction %s activation", auction.id)

    return len(auctions)


async def _close_expired_auctions(session: AsyncSession) -> int:
    from app.services.notification import notify_auction_won

    now = func.now()
    stmt = (
        select(Auction)
        .where(Auction.status == AuctionStatus.LIVE)
        .where(Auction.end_time <= now)
        .with_for_update(skip_locked=True)
    )
    result = await session.execute(stmt)
    auctions = list(result.scalars().all())

    for auction in auctions:
        auction.status = AuctionStatus.ENDED

        bids_stmt = select(Bid).where(Bid.auction_id == auction.id).order_by(Bid.amount.desc()).limit(1)
        top_result = await session.execute(bids_stmt)
        top_bid = top_result.scalar_one_or_none()

        if top_bid is not None:
            if auction.reserve_price is None or top_bid.amount >= auction.reserve_price:
                auction.status = AuctionStatus.SOLD
                auction.winner_user_id = top_bid.user_id

                existing = await session.execute(
                    select(Order).where(Order.auction_id == auction.id)
                )
                if existing.scalar_one_or_none() is None:
                    subtotal = auction.current_price
                    tax = round(subtotal * 0.08)
                    order_repo = BaseRepository(Order, session)
                    await order_repo.create(
                        user_id=top_bid.user_id,
                        auction_id=auction.id,
                        fulfillment_type=FulfillmentType.SHIPPING,
                        status=OrderStatus.PAYMENT_PENDING,
                        subtotal=subtotal,
                        shipping_fee=0,
                        tax=tax,
                        total=subtotal + tax,
                    )

                try:
                    winner = await session.get(User, top_bid.user_id)
                    product = await session.get(Product, auction.product_id)
                    if winner and product:
                        await notify_auction_won(
                            session=session,
                            user_id=winner.id,
                            email=winner.email,
                            auction_id=auction.id,
                            auction_title=product.title,
                            amount=auction.current_price,
                            user_name=winner.first_name,
                        )
                except Exception:
                    logger.exception("Failed to notify winner of auction %s", auction.id)
            else:
                auction.status = AuctionStatus.UNSOLD
        else:
            auction.status = AuctionStatus.UNSOLD

    if auctions:
        await session.commit()
        for auction in auctions:
            try:
                await manager.broadcast(str(auction.id), {
                    "type": "auction_status",
                    "auction_id": auction.id,
                    "status": auction.status.value,
                })
            except Exception:
                logger.exception("Failed to broadcast auction %s status", auction.id)

    return len(auctions)


async def run_auction_scheduler() -> None:
    logger.info("Auction scheduler started (interval=%ss)", CHECK_INTERVAL_SECONDS)
    while True:
        try:
            async with async_session_factory() as session:
                activated = await _activate_scheduled_auctions(session)
                if activated:
                    logger.info("Activated %d scheduled auction(s)", activated)
                closed = await _close_expired_auctions(session)
                if closed:
                    logger.info("Auto-closed %d expired auction(s)", closed)
        except asyncio.CancelledError:
            logger.info("Auction scheduler stopped")
            raise
        except Exception:
            logger.exception("Auction scheduler error")
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)
