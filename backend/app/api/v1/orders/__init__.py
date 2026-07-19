from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_current_user, get_db, require_staff_or_admin
from app.core.exceptions import BadRequestException
from app.models import (
    Auction,
    AuctionStatus,
    FulfillmentType,
    Order,
    OrderStatus,
    PickupAppointment,
    PickupAppointmentStatus,
    PickupLocation,
    Product,
    ShippingAddress,
    User,
)
from app.repositories import BaseRepository
from app.schemas import (
    CheckoutRequest,
    MessageResponse,
    OrderResponse,
    OrderUpdateRequest,
    PaginatedResponse,
    PickupAppointmentResponse,
    PickupLocationCreate,
    PickupLocationResponse,
    PickupLocationUpdate,
)

router = APIRouter()


async def _load_order(session: AsyncSession, order_id: int) -> Order | None:
    stmt = (
        select(Order)
        .options(
            selectinload(Order.auction).selectinload(Auction.product).selectinload(Product.images),
            selectinload(Order.auction).selectinload(Auction.product).selectinload(Product.category),
            selectinload(Order.shipping_address),
            selectinload(Order.pickup_appointment).selectinload(PickupAppointment.pickup_location),
        )
        .where(Order.id == order_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


@router.get("", response_model=PaginatedResponse[OrderResponse])
async def list_my_orders(
    page: int = 1,
    page_size: int = 20,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = (
        select(Order)
        .options(
            selectinload(Order.auction).selectinload(Auction.product).selectinload(Product.images),
            selectinload(Order.auction).selectinload(Auction.product).selectinload(Product.category),
        )
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    count_stmt = select(func.count(Order.id)).where(Order.user_id == user.id)
    total = (await session.execute(count_stmt)).scalar() or 0
    result = await session.execute(stmt)
    orders = result.scalars().all()
    return PaginatedResponse(
        items=[OrderResponse.model_validate(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


@router.get("/admin", response_model=PaginatedResponse[OrderResponse])
async def list_all_orders(
    page: int = 1,
    page_size: int = 20,
    status_filter: str | None = None,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    stmt = select(Order).options(
        selectinload(Order.auction).selectinload(Auction.product).selectinload(Product.images),
    )
    count_stmt = select(func.count(Order.id))
    if status_filter:
        stmt = stmt.where(Order.status == status_filter)
        count_stmt = count_stmt.where(Order.status == status_filter)
    stmt = stmt.order_by(Order.created_at.desc()).offset((page - 1) * page_size).limit(page_size)

    total = (await session.execute(count_stmt)).scalar() or 0
    result = await session.execute(stmt)
    orders = result.scalars().all()
    return PaginatedResponse(
        items=[OrderResponse.model_validate(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )


@router.delete("/{order_id}", response_model=MessageResponse)
async def delete_order(
    order_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    order = await _load_order(session, order_id)
    if order is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Order", order_id)
    if order.status in (OrderStatus.PAID, OrderStatus.PROCESSING, OrderStatus.COMPLETED):
        from app.core.exceptions import BadRequestException
        raise BadRequestException(f"Cannot delete order in {order.status.value} status")

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=admin.id,
        action="order.deleted",
        entity_type="order",
        entity_id=order_id,
        details={"status": order.status.value},
    )

    repo = BaseRepository(Order, session)
    await repo.delete(order_id)
    await session.commit()
    return MessageResponse(message="Order deleted")


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = await _load_order(session, order_id)
    if order is None or (order.user_id != user.id and user.role not in ("ADMIN", "STAFF")):
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Order", order_id)
    return OrderResponse.model_validate(order)


@router.post("/checkout", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def checkout(
    body: CheckoutRequest,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    auction = await session.execute(
        select(Auction)
        .options(selectinload(Auction.product))
        .where(Auction.id == body.auction_id)
    )
    auction = auction.scalar_one_or_none()
    if auction is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Auction", body.auction_id)
    if auction.status != AuctionStatus.SOLD:
        from app.core.exceptions import BadRequestException
        raise BadRequestException("Auction must be in SOLD status to checkout")
    if auction.winner_user_id != user.id:
        from app.core.exceptions import ForbiddenException
        raise ForbiddenException("Only the winning bidder can checkout")

    existing_order = await session.execute(
        select(Order).where(Order.auction_id == body.auction_id)
    )
    if existing_order.scalar_one_or_none():
        from app.core.exceptions import ConflictException
        raise ConflictException("Order already exists for this auction")

    if body.fulfillment_type not in ("SHIPPING", "PICKUP"):
        from app.core.exceptions import BadRequestException
        raise BadRequestException("fulfillment_type must be SHIPPING or PICKUP")

    amount = auction.current_price
    subtotal = amount
    tax = round(amount * 0.08)  # 8% tax
    total = subtotal + tax

    fulfillment = FulfillmentType.SHIPPING if body.fulfillment_type == "SHIPPING" else FulfillmentType.PICKUP

    repo = BaseRepository(Order, session)
    order = await repo.create(
        user_id=user.id,
        auction_id=body.auction_id,
        fulfillment_type=fulfillment,
        status=OrderStatus.PAYMENT_PENDING,
        subtotal=subtotal,
        shipping_fee=0,
        tax=tax,
        total=total,
    )

    if body.shipping_address and body.fulfillment_type == "SHIPPING":
        addr_repo = BaseRepository(ShippingAddress, session)
        await addr_repo.create(
            user_id=user.id,
            order_id=order.id,
            address_line_1=body.shipping_address.address_line_1,
            address_line_2=body.shipping_address.address_line_2,
            city=body.shipping_address.city,
            state=body.shipping_address.state,
            postal_code=body.shipping_address.postal_code,
            country=body.shipping_address.country,
        )

    if body.pickup_location_id and body.appointment_time and body.fulfillment_type == "PICKUP":
        apt_repo = BaseRepository(PickupAppointment, session)
        await apt_repo.create(
            order_id=order.id,
            pickup_location_id=body.pickup_location_id,
            appointment_time=body.appointment_time,
            status=PickupAppointmentStatus.SCHEDULED,
        )

    await session.commit()
    loaded = await _load_auction_order(session, order.id)
    return OrderResponse.model_validate(loaded)


async def _load_auction_order(session: AsyncSession, order_id: int) -> Order | None:
    return await _load_order(session, order_id)


ORDER_STATUS_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PAYMENT_PENDING: {OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAID: {OrderStatus.PROCESSING, OrderStatus.REFUNDED},
    OrderStatus.PROCESSING: {OrderStatus.READY_FOR_PICKUP, OrderStatus.READY_TO_SHIP, OrderStatus.CANCELLED},
    OrderStatus.READY_FOR_PICKUP: {OrderStatus.COMPLETED},
    OrderStatus.READY_TO_SHIP: {OrderStatus.SHIPPED},
    OrderStatus.SHIPPED: {OrderStatus.COMPLETED},
    OrderStatus.COMPLETED: set(),
    OrderStatus.CANCELLED: set(),
    OrderStatus.REFUNDED: set(),
}


@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: int,
    body: OrderUpdateRequest,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_staff_or_admin),
):
    order = await _load_order(session, order_id)
    if order is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Order", order_id)

    updates = body.model_dump(exclude_none=True)

    if "status" in updates:
        new_status_str = updates["status"]
        try:
            new_status = OrderStatus(new_status_str)
        except ValueError:
            raise BadRequestException(f"Invalid order status: {new_status_str}")

        old_status = order.status
        allowed = ORDER_STATUS_TRANSITIONS.get(old_status, set())
        if new_status not in allowed:
            raise BadRequestException(
                f"Cannot transition order from {old_status.value} to {new_status.value}"
            )

        updates["status"] = new_status

    for key, value in updates.items():
        setattr(order, key, value)
    await session.commit()

    if "status" in updates:
        from app.api.v1.admin import log_audit
        await log_audit(
            session=session,
            actor_user_id=admin.id,
            action="order.status_changed",
            entity_type="order",
            entity_id=order_id,
            details={"old_status": old_status.value, "new_status": updates["status"].value},
        )

        try:
            from app.services.notification import (
                notify_payment_received,
                notify_shipping_update,
                notify_pickup_ready,
            )
            user = await session.get(User, order.user_id)
            if user:
                if updates["status"] == OrderStatus.PAID:
                    await notify_payment_received(
                        session, user.id, user.email, order_id, order.total, user.first_name,
                    )
                elif updates["status"] == OrderStatus.SHIPPED:
                    tracking = getattr(order, "tracking_number", None)
                    await notify_shipping_update(
                        session, user.id, user.email, order_id, "SHIPPED", tracking, user.first_name,
                    )
                elif updates["status"] == OrderStatus.READY_FOR_PICKUP:
                    loc_name = "our location"
                    if order.pickup_appointment and order.pickup_appointment.pickup_location:
                        loc_name = order.pickup_appointment.pickup_location.name
                    await notify_pickup_ready(
                        session, user.id, user.email, order_id, loc_name, user.first_name,
                    )
        except Exception:
            pass

    loaded = await _load_order(session, order_id)
    return OrderResponse.model_validate(loaded)


# --- Pickup Location Management ---

@router.get("/pickup-locations", response_model=list[PickupLocationResponse])
async def list_pickup_locations(session: AsyncSession = Depends(get_db)):
    result = await session.execute(
        select(PickupLocation).where(PickupLocation.is_active)
    )
    return [PickupLocationResponse.model_validate(loc) for loc in result.scalars().all()]


@router.post("/pickup-locations", response_model=PickupLocationResponse, status_code=status.HTTP_201_CREATED)
async def create_pickup_location(
    body: PickupLocationCreate,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    repo = BaseRepository(PickupLocation, session)
    loc = await repo.create(
        name=body.name,
        address=body.address,
        city=body.city,
        state=body.state,
        postal_code=body.postal_code,
        is_active=True,
    )
    await session.commit()
    return PickupLocationResponse.model_validate(loc)


@router.delete("/pickup-locations/{location_id}", response_model=MessageResponse)
async def delete_pickup_location(
    location_id: int,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    appointment_count = await session.scalar(
        select(func.count(PickupAppointment.id)).where(PickupAppointment.pickup_location_id == location_id)
    )
    if appointment_count and appointment_count > 0:
        from app.core.exceptions import BadRequestException
        raise BadRequestException("Cannot delete pickup location that has appointments")

    repo = BaseRepository(PickupLocation, session)
    deleted = await repo.delete(location_id)
    if not deleted:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("PickupLocation", location_id)
    await session.commit()
    return MessageResponse(message="Pickup location deleted")


@router.patch("/pickup-locations/{location_id}", response_model=PickupLocationResponse)
async def update_pickup_location(
    location_id: int,
    body: PickupLocationUpdate,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    repo = BaseRepository(PickupLocation, session)
    updates = body.model_dump(exclude_none=True)
    loc = await repo.update(location_id, **updates)
    if loc is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("PickupLocation", location_id)
    await session.commit()
    return PickupLocationResponse.model_validate(loc)


PICKUP_APPOINTMENT_TRANSITIONS: dict[PickupAppointmentStatus, set[PickupAppointmentStatus]] = {
    PickupAppointmentStatus.SCHEDULED: {PickupAppointmentStatus.READY, PickupAppointmentStatus.CANCELLED},
    PickupAppointmentStatus.READY: {PickupAppointmentStatus.COMPLETED, PickupAppointmentStatus.MISSED, PickupAppointmentStatus.CANCELLED},
    PickupAppointmentStatus.COMPLETED: set(),
    PickupAppointmentStatus.MISSED: set(),
    PickupAppointmentStatus.CANCELLED: set(),
}


@router.patch("/{order_id}/pickup-status", response_model=PickupAppointmentResponse)
async def update_pickup_appointment_status(
    order_id: int,
    status: str,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    order = await _load_order(session, order_id)
    if order is None:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Order", order_id)

    appointment = order.pickup_appointment
    if appointment is None:
        raise BadRequestException("Order does not have a pickup appointment")

    try:
        new_status = PickupAppointmentStatus(status)
    except ValueError:
        raise BadRequestException(f"Invalid pickup status: {status}")

    old_status = appointment.status
    allowed = PICKUP_APPOINTMENT_TRANSITIONS.get(old_status, set())
    if new_status not in allowed:
        raise BadRequestException(
            f"Cannot transition pickup from {old_status.value} to {new_status.value}"
        )

    appointment.status = new_status
    await session.commit()

    from app.api.v1.admin import log_audit
    await log_audit(
        session=session,
        actor_user_id=_.id if hasattr(_, 'id') else None,
        action="pickup.status_changed",
        entity_type="pickup_appointment",
        entity_id=appointment.id,
        details={"old_status": old_status.value, "new_status": new_status.value, "order_id": order_id},
    )

    loaded = await _load_order(session, order_id)
    return PickupAppointmentResponse.model_validate(loaded.pickup_appointment)


@router.get("/pickup-appointments", response_model=PaginatedResponse[PickupAppointmentResponse])
async def list_pickup_appointments(
    page: int = 1,
    page_size: int = 20,
    status_filter: str | None = None,
    session: AsyncSession = Depends(get_db),
    _=Depends(require_staff_or_admin),
):
    query = select(PickupAppointment).options(
        selectinload(PickupAppointment.order),
        selectinload(PickupAppointment.pickup_location),
    )
    count_query = select(func.count(PickupAppointment.id))
    if status_filter:
        query = query.where(PickupAppointment.status == status_filter)
        count_query = count_query.where(PickupAppointment.status == status_filter)
    query = query.order_by(PickupAppointment.appointment_time.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    total = (await session.execute(count_query)).scalar() or 0
    result = await session.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=[PickupAppointmentResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=-(-total // page_size) if total else 0,
    )
