from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.exceptions import BadRequestException, NotFoundException
from app.models import (
    Order,
    OrderStatus,
    PickupAppointment,
    PickupAppointmentStatus,
    PickupLocation,
    User,
    UserRole,
)


class TestShipping:
    async def test_update_order_with_tracking(self):
        from app.api.v1.orders import update_order
        from app.schemas import OrderUpdateRequest

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        order = Order(
            id=1, user_id=1, auction_id=1,
            fulfillment_type="SHIPPING",
            status=OrderStatus.PAID,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            created_at=now, updated_at=now,
        )

        body = OrderUpdateRequest(status="PROCESSING", carrier="UPS", tracking_number="1Z999AA10123456784")

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                with patch("app.services.notification.notify_shipping_update", AsyncMock()):
                    result = await update_order(1, body, session=mock_session, admin=admin)

        assert result.status == "PROCESSING"
        mock_session.commit.assert_called_once()

    async def test_update_order_carrier_only(self):
        from app.api.v1.orders import update_order
        from app.schemas import OrderUpdateRequest

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        order = Order(
            id=1, user_id=1, auction_id=1,
            fulfillment_type="SHIPPING",
            status=OrderStatus.PAID,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            carrier=None, tracking_number=None,
            created_at=now, updated_at=now,
        )

        body = OrderUpdateRequest(carrier="FedEx", tracking_number="FDX123456")

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                result = await update_order(1, body, session=mock_session, admin=admin)

        assert order.carrier == "FedEx"
        assert order.tracking_number == "FDX123456"

    async def test_order_shipped_sends_notification(self):
        from app.api.v1.orders import update_order
        from app.schemas import OrderUpdateRequest

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        order = Order(
            id=1, user_id=1, auction_id=1,
            fulfillment_type="SHIPPING",
            status=OrderStatus.PROCESSING,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            carrier="UPS", tracking_number="1Z999",
            created_at=now, updated_at=now,
        )

        mock_session.get = AsyncMock(return_value=User(
            id=1, email="u@t.com", first_name="U", last_name="U",
            role=UserRole.USER, is_active=True, is_verified=True,
        ))

        # Must go through READY_TO_SHIP first
        order.status = OrderStatus.READY_TO_SHIP

        body = OrderUpdateRequest(status="SHIPPED")

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                with patch("app.services.notification.notify_shipping_update", AsyncMock()) as mock_notify:
                    result = await update_order(1, body, session=mock_session, admin=admin)

        assert result.status == "SHIPPED"
        mock_notify.assert_awaited_once()


class TestPickup:
    async def test_pickup_appointment_transition_scheduled_to_ready(self):
        from app.api.v1.orders import update_pickup_appointment_status

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        location = PickupLocation(id=1, name="Warehouse", address="123 St", city="NY", state="NY", postal_code="10001", is_active=True)

        appointment = PickupAppointment(
            id=1, order_id=1, pickup_location_id=1,
            appointment_time=now, status=PickupAppointmentStatus.SCHEDULED,
        )
        appointment.pickup_location = location

        order = Order(
            id=1, user_id=1, auction_id=1,
            status=OrderStatus.READY_FOR_PICKUP,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            created_at=now, updated_at=now,
        )
        order.pickup_appointment = appointment

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                with patch("app.services.notification.notify_pickup_ready", AsyncMock()):
                    result = await update_pickup_appointment_status(1, "READY", session=mock_session, _=admin)

        assert result.status == "READY"

    async def test_pickup_appointment_transition_ready_to_completed(self):
        from app.api.v1.orders import update_pickup_appointment_status

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        location = PickupLocation(id=1, name="Warehouse", address="123 St", city="NY", state="NY", postal_code="10001", is_active=True)
        appointment = PickupAppointment(
            id=1, order_id=1, pickup_location_id=1,
            appointment_time=now, status=PickupAppointmentStatus.READY,
        )
        appointment.pickup_location = location

        order = Order(
            id=1, user_id=1, auction_id=1,
            status=OrderStatus.READY_FOR_PICKUP,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            created_at=now, updated_at=now,
        )
        order.pickup_appointment = appointment

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                result = await update_pickup_appointment_status(1, "COMPLETED", session=mock_session, _=admin)

        assert result.status == "COMPLETED"

    async def test_pickup_appointment_invalid_transition(self):
        from app.api.v1.orders import update_pickup_appointment_status

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        location = PickupLocation(id=1, name="Warehouse", address="123 St", city="NY", state="NY", postal_code="10001", is_active=True)
        appointment = PickupAppointment(
            id=1, order_id=1, pickup_location_id=1,
            appointment_time=now, status=PickupAppointmentStatus.SCHEDULED,
        )
        appointment.pickup_location = location

        order = Order(
            id=1, user_id=1, auction_id=1,
            status=OrderStatus.READY_FOR_PICKUP,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            created_at=now, updated_at=now,
        )
        order.pickup_appointment = appointment

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                with pytest.raises(BadRequestException, match="Cannot transition"):
                    await update_pickup_appointment_status(1, "COMPLETED", session=mock_session, _=admin)

    async def test_pickup_appointment_no_appointment(self):
        from app.api.v1.orders import update_pickup_appointment_status

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        order = Order(
            id=1, user_id=1, auction_id=1,
            status=OrderStatus.PAYMENT_PENDING,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            created_at=now, updated_at=now,
        )
        order.pickup_appointment = None

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with pytest.raises(BadRequestException, match="does not have a pickup"):
                await update_pickup_appointment_status(1, "READY", session=mock_session, _=admin)

    async def test_pickup_appointment_invalid_status_value(self):
        from app.api.v1.orders import update_pickup_appointment_status

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        location = PickupLocation(id=1, name="Warehouse", address="123 St", city="NY", state="NY", postal_code="10001", is_active=True)
        appointment = PickupAppointment(
            id=1, order_id=1, pickup_location_id=1,
            appointment_time=now, status=PickupAppointmentStatus.SCHEDULED,
        )
        appointment.pickup_location = location

        order = Order(
            id=1, user_id=1, auction_id=1,
            status=OrderStatus.READY_FOR_PICKUP,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            created_at=now, updated_at=now,
        )
        order.pickup_appointment = appointment

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with pytest.raises(BadRequestException, match="Invalid pickup status"):
                await update_pickup_appointment_status(1, "INVALID", session=mock_session, _=admin)


class TestPickupLocations:
    async def test_create_pickup_location(self):
        from app.api.v1.orders import create_pickup_location
        from app.schemas import PickupLocationCreate

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        body = PickupLocationCreate(name="Downtown", address="123 Main", city="NY", state="NY", postal_code="10001")

        expected = PickupLocation(id=1, name="Downtown", address="123 Main", city="NY", state="NY", postal_code="10001", is_active=True)

        with patch("app.repositories.BaseRepository.create", AsyncMock(return_value=expected)):
            result = await create_pickup_location(body, session=mock_session, _=admin)

        assert result.name == "Downtown"
        assert result.is_active is True
        mock_session.commit.assert_called_once()
