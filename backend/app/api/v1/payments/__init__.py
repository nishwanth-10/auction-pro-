from datetime import datetime

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_current_user, get_db, require_staff_or_admin
from app.models import Auction, Order, OrderStatus, Payment, PaymentStatus, Product, User
from app.schemas import PaginatedResponse
from app.services.payment import create_payment_intent, record_payment, verify_webhook_signature

router = APIRouter()


class PaymentResponse(BaseModel):
    id: int
    order_id: int
    provider: str
    provider_payment_id: str
    amount: int
    currency: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=PaginatedResponse[PaymentResponse])
async def list_my_payments(
    page: int = 1,
    page_size: int = 20,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = (
        select(Payment)
        .join(Order, Order.id == Payment.order_id)
        .where(Order.user_id == user.id)
        .order_by(Payment.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    count_stmt = select(func.count(Payment.id)).select_from(Payment).join(Order, Order.id == Payment.order_id).where(Order.user_id == user.id)
    total = (await session.execute(count_stmt)).scalar() or 0
    result = await session.execute(stmt)
    payments = result.scalars().all()
    return PaginatedResponse(
        items=[PaymentResponse.model_validate(p) for p in payments],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


@router.get("/admin", response_model=PaginatedResponse[PaymentResponse])
async def list_all_payments(
    page: int = 1,
    page_size: int = 20,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    stmt = select(Payment).order_by(Payment.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    count_stmt = select(func.count(Payment.id))
    total = (await session.execute(count_stmt)).scalar() or 0
    result = await session.execute(stmt)
    payments = result.scalars().all()
    return PaginatedResponse(
        items=[PaymentResponse.model_validate(p) for p in payments],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = select(Payment).where(Payment.id == payment_id)
    result = await session.execute(stmt)
    payment = result.scalar_one_or_none()
    if payment is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Payment", payment_id)
    return PaymentResponse.model_validate(payment)


@router.post("/create-payment-intent/{order_id}")
async def create_order_payment_intent(
    order_id: int,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = (
        select(Order)
        .options(selectinload(Order.auction).selectinload(Auction.product).selectinload(Product.images))
        .where(Order.id == order_id, Order.user_id == user.id)
    )
    result = await session.execute(stmt)
    order = result.scalar_one_or_none()

    if order is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Order", order_id)

    if order.status != OrderStatus.PAYMENT_PENDING:
        from app.core.exceptions import BadRequestException
        raise BadRequestException("Order is not in PAYMENT_PENDING status")

    try:
        intent_data = await create_payment_intent(order)
    except ValueError as e:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(str(e))

    await record_payment(
        session=session,
        order_id=order.id,
        provider="stripe",
        provider_payment_id=intent_data["payment_intent_id"],
        amount=order.total,
        status=PaymentStatus.PENDING.value,
    )
    await session.commit()

    return {
        "client_secret": intent_data["client_secret"],
        "payment_intent_id": intent_data["payment_intent_id"],
        "amount": order.total,
    }


@router.post("/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    try:
        event = verify_webhook_signature(payload, sig_header)
    except ValueError as e:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(str(e))

    if event["type"] == "payment_intent.succeeded":
        intent = event["data"]["object"]
        order_id = int(intent["metadata"].get("order_id", 0))
        if order_id:
            from app.database.session import async_session_factory

            async with async_session_factory() as session:
                payment_stmt = select(Payment).where(
                    Payment.provider == "stripe",
                    Payment.provider_payment_id == intent["id"],
                )
                payment_result = await session.execute(payment_stmt)
                payment = payment_result.scalar_one_or_none()
                if payment:
                    payment.status = PaymentStatus.SUCCEEDED

                order_stmt = select(Order).where(Order.id == order_id)
                order_result = await session.execute(order_stmt)
                order = order_result.scalar_one_or_none()
                if order:
                    order.status = OrderStatus.PAID

                await session.commit()

    elif event["type"] == "payment_intent.payment_failed":
        intent = event["data"]["object"]
        order_id = int(intent["metadata"].get("order_id", 0))
        if order_id:
            from app.database.session import async_session_factory

            async with async_session_factory() as session:
                payment_stmt = select(Payment).where(
                    Payment.provider == "stripe",
                    Payment.provider_payment_id == intent["id"],
                )
                payment_result = await session.execute(payment_stmt)
                payment = payment_result.scalar_one_or_none()
                if payment:
                    payment.status = PaymentStatus.FAILED

                await session.commit()

    return {"received": True}
