"""End-to-end tests for the auction platform.

These tests verify the full user flow:
  Register → Login → Browse auctions → View auction → Place bid → Win auction
  → Checkout → Pay → Complete fulfillment

Requires a running database. Skips if no DB connection.
"""

import asyncio
import os
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from app.models import (
    Auction,
    AuctionStatus,
    Bid,
    FulfillmentType,
    Order,
    OrderStatus,
    PickupAppointment,
    PickupAppointmentStatus,
    PickupLocation,
    Product,
    ProductImage,
    User,
    UserRole,
)


@pytest.mark.skipif(
    os.environ.get("SKIP_E2E", "1") == "1",
    reason="E2E tests require a real database",
)
class TestCompleteFlow:
    async def test_full_user_flow(self, db_session):
        """Test the complete user flow from registration through fulfillment."""
        from app.api.v1.auth import register
        from app.api.v1.auctions import list_auctions, get_auction, place_bid, _bid_rates
        from app.api.v1.orders import checkout
        from app.schemas import RegisterRequest, PlaceBidRequest, CheckoutRequest, ShippingAddressCreate

        _bid_rates.clear()
        session = db_session

        # Clean up any test data
        # 1. Register two users
        req1 = RegisterRequest(
            email=f"buyer_{asyncio.get_event_loop().time()}@test.com",
            password="Pass1234",
            confirm_password="Pass1234",
            first_name="Test",
            last_name="Buyer",
        )
        user1, at1, rt1 = await register(req1, session=session)

        req2 = RegisterRequest(
            email=f"bidder_{asyncio.get_event_loop().time()}@test.com",
            password="Pass1234",
            confirm_password="Pass1234",
            first_name="Test",
            last_name="Bidder",
        )
        user2, at2, rt2 = await register(req2, session=session)

        # 2. Create a product (admin action)
        from app.api.v1.categories import create_category
        from app.api.v1.products import create_product
        from app.schemas import CategoryCreate, ProductCreate

        admin = User(id=0, email="admin@t.com", first_name="A", last_name="A",
                     role=UserRole.ADMIN, is_active=True, is_verified=True)

        cat = await create_category(CategoryCreate(name="E2E Cat"), session=session, admin=admin)

        prod = await create_product(
            ProductCreate(title="E2E Product", description="Test", condition="New", category_id=cat.id),
            session=session,
            admin=admin,
        )

        # 3. Create an auction
        from app.api.v1.auctions import create_auction
        from app.schemas import AuctionCreate

        now = datetime.now(timezone.utc)
        auction = await create_auction(
            AuctionCreate(
                product_id=prod.id,
                start_time=now - timedelta(hours=1),
                end_time=now + timedelta(hours=1),
                starting_price=1000,
                bid_increment=100,
            ),
            session=session,
            admin=admin,
        )

        # 4. Start the auction
        from app.api.v1.auctions import start_auction
        with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
            started = await start_auction(auction.id, session=session, admin=admin)
        assert started.status == "LIVE"

        # 5. List auctions
        with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
            auctions = await list_auctions(session=session)
        assert len(auctions.items) > 0

        # 6. View auction
        with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
            detail = await get_auction(auction.id, session=session)
        assert detail.status == "LIVE"

        # 7. User2 places the first bid
        with (
            patch("app.websocket.manager.manager.broadcast", AsyncMock()),
            patch("app.services.notification.notify_outbid", AsyncMock()),
        ):
            bid1 = await place_bid(auction.id, PlaceBidRequest(amount=1100), session=session, user=user2)
        assert bid1.amount == 1100

        # 8. User1 places a higher bid (outbids user2)
        with (
            patch("app.websocket.manager.manager.broadcast", AsyncMock()),
            patch("app.services.notification.notify_outbid", AsyncMock()),
        ):
            bid2 = await place_bid(auction.id, PlaceBidRequest(amount=1500), session=session, user=user1)
        assert bid2.amount == 1500

        # 9. End the auction - user1 wins
        from app.api.v1.auctions import end_auction
        with (
            patch("app.websocket.manager.manager.broadcast", AsyncMock()),
            patch("app.services.notification.notify_auction_won", AsyncMock()),
        ):
            ended = await end_auction(auction.id, session=session, admin=admin)
        assert ended.status == "SOLD"
        assert ended.winner_user_id == user1.id

        # 10. Checkout as winner
        from app.api.v1.orders import _load_order
        order_result = await checkout(
            CheckoutRequest(
                auction_id=auction.id,
                fulfillment_type="SHIPPING",
                shipping_address=ShippingAddressCreate(
                    address_line_1="123 Main St",
                    city="New York",
                    state="NY",
                    postal_code="10001",
                ),
            ),
            session=session,
            user=user1,
        )
        assert order_result.status == "PAYMENT_PENDING"
        assert order_result.subtotal == 1500

        # 11. Update order to PAID (simulating payment webhook)
        from app.api.v1.orders import update_order
        from app.schemas import OrderUpdateRequest
        with patch("app.services.notification.notify_payment_received", AsyncMock()):
            paid = await update_order(
                order_result.id,
                OrderUpdateRequest(status="PAID"),
                session=session,
                admin=admin,
            )
        assert paid.status == "PAID"

        # 12. Update to PROCESSING → READY_TO_SHIP → SHIPPED
        from app.api.v1.orders import update_order
        with patch("app.api.v1.admin.log_audit", AsyncMock()):
            with patch("app.services.notification.notify_shipping_update", AsyncMock()):
                processing = await update_order(
                    order_result.id,
                    OrderUpdateRequest(status="PROCESSING"),
                    session=session,
                    admin=admin,
                )
                assert processing.status == "PROCESSING"

                ready_to_ship = await update_order(
                    order_result.id,
                    OrderUpdateRequest(status="READY_TO_SHIP"),
                    session=session,
                    admin=admin,
                )
                assert ready_to_ship.status == "READY_TO_SHIP"

                shipped = await update_order(
                    order_result.id,
                    OrderUpdateRequest(
                        status="SHIPPED",
                        carrier="UPS",
                        tracking_number="1Z999AA10123456784",
                    ),
                    session=session,
                    admin=admin,
                )
                assert shipped.status == "SHIPPED"
                assert shipped.carrier == "UPS"

        # Clean up test data
        await session.rollback()


@pytest.mark.skipif(
    os.environ.get("SKIP_E2E", "1") == "1",
    reason="E2E tests require a real database",
)
class TestPickupFlow:
    async def test_pickup_flow(self, db_session):
        from app.api.v1.auth import register
        from app.api.v1.auctions import create_auction, start_auction, end_auction, place_bid, _bid_rates
        from app.api.v1.orders import checkout, create_pickup_location, update_pickup_appointment_status
        from app.schemas import (
            RegisterRequest, AuctionCreate, PlaceBidRequest,
            CheckoutRequest, PickupLocationCreate, PickupLocationUpdate,
        )

        _bid_rates.clear()
        session = db_session
        admin = User(id=0, email="admin@t.com", first_name="A", last_name="A",
                     role=UserRole.ADMIN, is_active=True, is_verified=True)

        # Create a pickup location
        import random
        loc = await create_pickup_location(
            PickupLocationCreate(
                name=f"E2E Pickup {random.randint(1, 10000)}",
                address="456 Oak Ave",
                city="Chicago",
                state="IL",
                postal_code="60601",
            ),
            session=session, _=admin,
        )

        # Register user
        req = RegisterRequest(
            email=f"pickup_user_{asyncio.get_event_loop().time()}@test.com",
            password="Pass1234",
            confirm_password="Pass1234",
            first_name="Pickup",
            last_name="Test",
        )
        user, at, rt = await register(req, session=session)

        # Create category, product, auction
        from app.api.v1.categories import create_category
        from app.api.v1.products import create_product
        from app.schemas import CategoryCreate, ProductCreate

        cat = await create_category(CategoryCreate(name="Pickup Cat"), session=session, admin=admin)
        prod = await create_product(
            ProductCreate(title="Pickup Product", description="Test"),
            session=session, admin=admin,
        )

        now = datetime.now(timezone.utc)
        auction = await create_auction(
            AuctionCreate(
                product_id=prod.id,
                start_time=now - timedelta(hours=1),
                end_time=now + timedelta(hours=1),
                starting_price=2000, bid_increment=100,
            ),
            session=session, admin=admin,
        )

        with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
            await start_auction(auction.id, session=session, admin=admin)

        with (
            patch("app.websocket.manager.manager.broadcast", AsyncMock()),
            patch("app.services.notification.notify_outbid", AsyncMock()),
        ):
            await place_bid(auction.id, PlaceBidRequest(amount=2100), session=session, user=user)

        with (
            patch("app.websocket.manager.manager.broadcast", AsyncMock()),
            patch("app.services.notification.notify_auction_won", AsyncMock()),
        ):
            ended = await end_auction(auction.id, session=session, admin=admin)

        # Checkout with pickup
        apt_time = datetime.now(timezone.utc) + timedelta(days=1)
        order_result = await checkout(
            CheckoutRequest(
                auction_id=auction.id,
                fulfillment_type="PICKUP",
                pickup_location_id=loc.id,
                appointment_time=apt_time,
            ),
            session=session,
            user=user,
        )
        assert order_result.status == "PAYMENT_PENDING"
        assert order_result.pickup_appointment is not None

        # Mark as paid → processing → ready for pickup
        from app.api.v1.orders import update_order
        from app.schemas import OrderUpdateRequest

        with patch("app.services.notification.notify_payment_received", AsyncMock()):
            await update_order(order_result.id, OrderUpdateRequest(status="PAID"), session=session, admin=admin)

        with patch("app.api.v1.admin.log_audit", AsyncMock()):
            await update_order(order_result.id, OrderUpdateRequest(status="PROCESSING"), session=session, admin=admin)

        with (
            patch("app.api.v1.admin.log_audit", AsyncMock()),
            patch("app.services.notification.notify_pickup_ready", AsyncMock()),
        ):
            ready = await update_order(order_result.id, OrderUpdateRequest(status="READY_FOR_PICKUP"), session=session, admin=admin)
        assert ready.status == "READY_FOR_PICKUP"

        # Transition pickup appointment: SCHEDULED → READY → COMPLETED
        with (
            patch("app.api.v1.admin.log_audit", AsyncMock()),
            patch("app.services.notification.notify_pickup_ready", AsyncMock()),
        ):
            apt_ready = await update_pickup_appointment_status(order_result.id, "READY", session=session, _=admin)
        assert apt_ready.status == "READY"

        with patch("app.api.v1.admin.log_audit", AsyncMock()):
            apt_done = await update_pickup_appointment_status(order_result.id, "COMPLETED", session=session, _=admin)
        assert apt_done.status == "COMPLETED"

        await session.rollback()
