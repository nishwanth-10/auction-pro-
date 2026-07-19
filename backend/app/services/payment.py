import stripe
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Order, Payment

stripe.api_key = settings.STRIPE_SECRET_KEY


async def create_payment_intent(order: Order) -> dict:
    if not stripe.api_key:
        raise ValueError("Stripe secret key not configured")

    intent = stripe.PaymentIntent.create(
        amount=order.total,
        currency="usd",
        metadata={
            "order_id": str(order.id),
            "user_id": str(order.user_id),
        },
    )
    return {
        "client_secret": intent.client_secret,
        "payment_intent_id": intent.id,
    }


async def record_payment(
    session: AsyncSession,
    order_id: int,
    provider: str,
    provider_payment_id: str,
    amount: int,
    currency: str = "USD",
    status: str = "PENDING",
) -> Payment:
    from app.repositories import BaseRepository

    repo = BaseRepository(Payment, session)
    payment = await repo.create(
        order_id=order_id,
        provider=provider,
        provider_payment_id=provider_payment_id,
        amount=amount,
        currency=currency,
        status=status,
    )
    return payment


def verify_webhook_signature(payload: bytes, sig_header: str) -> dict:
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise ValueError("Stripe webhook secret not configured")
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
        return event
    except stripe.error.SignatureVerificationError:
        raise ValueError("Invalid webhook signature")
