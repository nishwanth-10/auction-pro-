import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Notification
from app.repositories import BaseRepository
from app.services.email import (
    render_outbid_template,
    render_auction_won_template,
    render_auction_lost_template,
    render_payment_received_template,
    render_shipping_update_template,
    render_pickup_ready_template,
    send_email,
)

logger = logging.getLogger("notification")


async def create_notification(
    session: AsyncSession,
    user_id: int,
    type: str,
    title: str,
    message: str,
    email_to: str | None = None,
    email_subject: str | None = None,
    email_html: str | None = None,
) -> Notification:
    repo = BaseRepository(Notification, session)
    notification = await repo.create(
        user_id=user_id,
        type=type,
        title=title,
        message=message,
        is_read=False,
    )
    await session.flush()

    if email_to and email_subject and email_html:
        try:
            send_email(to=email_to, subject=email_subject, html_body=email_html)
        except Exception:
            logger.exception("Failed to send %s email to %s", type, email_to)

    return notification


async def notify_outbid(
    session: AsyncSession,
    user_id: int,
    email: str,
    auction_id: int,
    auction_title: str,
    new_amount: int,
    user_name: str,
) -> Notification:
    title = "You've been outbid!"
    message = f"Someone placed a higher bid of ${new_amount/100:.2f} on {auction_title}"
    html = render_outbid_template(
        user_name=user_name,
        auction_title=auction_title,
        new_amount=f"${new_amount/100:.2f}",
        auction_url=f"{settings.FRONTEND_URL}/auctions/{auction_id}",
    )
    return await create_notification(
        session=session,
        user_id=user_id,
        type="outbid",
        title=title,
        message=message,
        email_to=email,
        email_subject=f"You've been outbid on {auction_title}",
        email_html=html,
    )


async def notify_auction_won(
    session: AsyncSession,
    user_id: int,
    email: str,
    auction_id: int,
    auction_title: str,
    amount: int,
    user_name: str,
) -> Notification:
    title = "You won the auction!"
    message = f"Congratulations! You won {auction_title} for ${amount/100:.2f}"
    html = render_auction_won_template(
        user_name=user_name,
        auction_title=auction_title,
        amount=f"${amount/100:.2f}",
        checkout_url=f"{settings.FRONTEND_URL}/checkout/{auction_id}",
    )
    return await create_notification(
        session=session,
        user_id=user_id,
        type="auction_won",
        title=title,
        message=message,
        email_to=email,
        email_subject=f"You won {auction_title}!",
        email_html=html,
    )


async def notify_auction_lost(
    session: AsyncSession,
    user_id: int,
    email: str,
    auction_title: str,
    user_name: str,
) -> Notification:
    title = "Auction lost"
    message = f"Unfortunately, you did not win {auction_title}"
    html = render_auction_lost_template(
        user_name=user_name,
        auction_title=auction_title,
    )
    return await create_notification(
        session=session,
        user_id=user_id,
        type="auction_lost",
        title=title,
        message=message,
        email_to=email,
        email_subject=f"Update on {auction_title}",
        email_html=html,
    )


async def notify_payment_received(
    session: AsyncSession,
    user_id: int,
    email: str,
    order_id: int,
    amount: int,
    user_name: str,
) -> Notification:
    title = "Payment received"
    message = f"Your payment of ${amount/100:.2f} has been confirmed"
    html = render_payment_received_template(
        user_name=user_name,
        amount=f"${amount/100:.2f}",
        order_url=f"{settings.FRONTEND_URL}/orders/{order_id}",
    )
    return await create_notification(
        session=session,
        user_id=user_id,
        type="payment_received",
        title=title,
        message=message,
        email_to=email,
        email_subject="Payment confirmed!",
        email_html=html,
    )


async def notify_shipping_update(
    session: AsyncSession,
    user_id: int,
    email: str,
    order_id: int,
    status: str,
    tracking: str | None,
    user_name: str,
) -> Notification:
    title = "Shipping update"
    message = f"Your order #{order_id} is now: {status}"
    if tracking:
        message += f" (Tracking: {tracking})"
    html = render_shipping_update_template(
        user_name=user_name,
        order_id=str(order_id),
        status=status,
        tracking=tracking or "N/A",
        order_url=f"{settings.FRONTEND_URL}/orders/{order_id}",
    )
    return await create_notification(
        session=session,
        user_id=user_id,
        type="shipping_update",
        title=title,
        message=message,
        email_to=email,
        email_subject=f"Shipping update for order #{order_id}",
        email_html=html,
    )


async def notify_pickup_ready(
    session: AsyncSession,
    user_id: int,
    email: str,
    order_id: int,
    location_name: str,
    user_name: str,
) -> Notification:
    title = "Ready for pickup!"
    message = f"Your order #{order_id} is ready for pickup at {location_name}"
    html = render_pickup_ready_template(
        user_name=user_name,
        order_id=str(order_id),
        location_name=location_name,
        order_url=f"{settings.FRONTEND_URL}/orders/{order_id}",
    )
    return await create_notification(
        session=session,
        user_id=user_id,
        type="pickup_ready",
        title=title,
        message=message,
        email_to=email,
        email_subject="Ready for pickup!",
        email_html=html,
    )


from app.core.config import settings
