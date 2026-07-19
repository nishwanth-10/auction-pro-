from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models import (
    Auction,
    AuctionStatus,
    Bid,
    Category,
    Order,
    OrderStatus,
    User,
    UserRole,
)
from app.schemas import (
    CategoryCreate,
    CategoryUpdate,
    CheckoutRequest,
    OrderUpdateRequest,
    PlaceBidRequest,
)


class TestCategories:
    async def test_create_category_success(self):
        from app.api.v1.categories import create_category

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )
        body = CategoryCreate(name="Art Supplies", description="For artists")

        mock_cat = Category(
            id=1, name="Art Supplies", slug="art-supplies",
            description="For artists", is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        with patch("app.repositories.BaseRepository.get_by", AsyncMock(return_value=None)):
            with patch("app.repositories.BaseRepository.create", AsyncMock(return_value=mock_cat)):
                with patch("app.api.v1.admin.log_audit", AsyncMock()):
                    result = await create_category(body, session=mock_session, admin=admin)

        assert result.name == "Art Supplies"
        assert result.slug == "art-supplies"
        mock_session.commit.assert_called_once()

    async def test_create_category_duplicate_slug(self):
        from app.api.v1.categories import create_category

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )
        body = CategoryCreate(name="Art Supplies")

        existing = Category(id=2, name="Art", slug="art-supplies", is_active=True)
        with patch("app.repositories.BaseRepository.get_by", AsyncMock(return_value=existing)):
            with pytest.raises(ConflictException, match="already exists"):
                await create_category(body, session=mock_session, admin=admin)

    async def test_list_categories(self):
        from app.api.v1.categories import list_categories

        mock_session = AsyncMock()
        cat1 = Category(
            id=1, name="A", slug="a", is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        cat2 = Category(
            id=2, name="B", slug="b", is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        with patch("app.repositories.BaseRepository.get_list", AsyncMock(return_value=([cat1, cat2], 2))):
            result = await list_categories(session=mock_session)

        assert len(result) == 2
        assert result[0].name == "A"
        assert result[1].name == "B"

    async def test_get_category_success(self):
        from app.api.v1.categories import get_category

        mock_session = AsyncMock()
        cat = Category(
            id=1, name="Test", slug="test", is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        with patch("app.repositories.BaseRepository.get", AsyncMock(return_value=cat)):
            result = await get_category(1, session=mock_session)

        assert result.id == 1
        assert result.name == "Test"

    async def test_get_category_not_found(self):
        from app.api.v1.categories import get_category

        mock_session = AsyncMock()
        with patch("app.repositories.BaseRepository.get", AsyncMock(return_value=None)):
            with pytest.raises(NotFoundException, match="Category with id 1 not found"):
                await get_category(1, session=mock_session)

    async def test_update_category_success(self):
        from app.api.v1.categories import update_category

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )
        body = CategoryUpdate(name="Updated Name")

        updated = Category(
            id=1, name="Updated Name", slug="updated-name", is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        with patch("app.repositories.BaseRepository.get_by", AsyncMock(return_value=None)):
            with patch("app.repositories.BaseRepository.update", AsyncMock(return_value=updated)):
                with patch("app.api.v1.admin.log_audit", AsyncMock()):
                    result = await update_category(1, body, session=mock_session, admin=admin)

        assert result.name == "Updated Name"
        assert result.slug == "updated-name"
        mock_session.commit.assert_called_once()

    async def test_update_category_not_found(self):
        from app.api.v1.categories import update_category

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )
        body = CategoryUpdate(name="No Matter")

        with patch("app.repositories.BaseRepository.get_by", AsyncMock(return_value=None)):
            with patch("app.repositories.BaseRepository.update", AsyncMock(return_value=None)):
                with pytest.raises(NotFoundException, match="Category with id 99 not found"):
                    await update_category(99, body, session=mock_session, admin=admin)

    async def test_update_category_duplicate_slug(self):
        from app.api.v1.categories import update_category

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )
        body = CategoryUpdate(name="Existing Slug")
        existing = Category(id=2, name="Existing", slug="existing-slug", is_active=True)

        with patch("app.repositories.BaseRepository.get_by", AsyncMock(return_value=existing)):
            with pytest.raises(ConflictException, match="already exists"):
                await update_category(1, body, session=mock_session, admin=admin)

    async def test_delete_category_success(self):
        from app.api.v1.categories import delete_category

        mock_session = AsyncMock()
        mock_session.scalar.return_value = None
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        with patch("app.repositories.BaseRepository.delete", AsyncMock(return_value=True)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                result = await delete_category(1, session=mock_session, admin=admin)

        assert result.message == "Category deleted"
        mock_session.commit.assert_called_once()

    async def test_delete_category_not_found(self):
        from app.api.v1.categories import delete_category

        mock_session = AsyncMock()
        mock_session.scalar.return_value = None
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        with patch("app.repositories.BaseRepository.delete", AsyncMock(return_value=False)):
            with pytest.raises(NotFoundException, match="Category with id 99 not found"):
                await delete_category(99, session=mock_session, admin=admin)

    async def test_delete_category_with_products_blocked(self):
        from app.api.v1.categories import delete_category

        mock_session = AsyncMock()
        mock_session.scalar.return_value = 1
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        with pytest.raises(BadRequestException, match="Cannot delete category that has products"):
            await delete_category(1, session=mock_session, admin=admin)


class TestAuctionLifecycle:
    async def test_start_auction_from_draft(self):
        from app.api.v1.auctions import start_auction

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, product_id=1, status=AuctionStatus.DRAFT,
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(hours=1),
            starting_price=1000, current_price=1000, bid_increment=100,
            created_at=now, updated_at=now,
        )

        with patch("app.api.v1.auctions._load_auction", AsyncMock(return_value=auction)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
                    result = await start_auction(1, session=mock_session, admin=admin)

        assert result.status == "LIVE"
        mock_session.commit.assert_called_once()

    async def test_start_auction_not_found(self):
        from app.api.v1.auctions import start_auction

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        with patch("app.api.v1.auctions._load_auction", AsyncMock(return_value=None)):
            with pytest.raises(NotFoundException, match="Auction with id 999 not found"):
                await start_auction(999, session=mock_session, admin=admin)

    async def test_start_auction_wrong_status(self):
        from app.api.v1.auctions import start_auction

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, product_id=1, status=AuctionStatus.LIVE,
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(hours=1),
            starting_price=1000, current_price=1000, bid_increment=100,
            created_at=now, updated_at=now,
        )

        with patch("app.api.v1.auctions._load_auction", AsyncMock(return_value=auction)):
            with pytest.raises(BadRequestException, match="Cannot start auction with status"):
                await start_auction(1, session=mock_session, admin=admin)

    async def test_end_auction_live_to_sold(self):
        from app.api.v1.auctions import end_auction

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, product_id=1, status=AuctionStatus.LIVE,
            start_time=now - timedelta(hours=2),
            end_time=now - timedelta(hours=1),
            current_price=5000, reserve_price=5000,
            starting_price=5000, bid_increment=100,
            created_at=now, updated_at=now,
        )

        mock_bid_result = MagicMock()
        mock_bid_result.scalar_one_or_none.return_value = Bid(
            id=1, auction_id=1, user_id=2, amount=5000,
        )
        mock_session.execute = AsyncMock(return_value=mock_bid_result)

        with patch("app.api.v1.auctions._load_auction", AsyncMock(return_value=auction)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
                    result = await end_auction(1, session=mock_session, admin=admin)

        assert result.status == "SOLD"
        mock_session.commit.assert_called_once()

    async def test_end_auction_live_to_unsold_no_bids(self):
        from app.api.v1.auctions import end_auction

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, product_id=1, status=AuctionStatus.LIVE,
            start_time=now - timedelta(hours=2),
            end_time=now - timedelta(hours=1),
            current_price=1000,
            starting_price=1000, bid_increment=100,
            created_at=now, updated_at=now,
        )

        mock_bid_result = MagicMock()
        mock_bid_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_bid_result)

        with patch("app.api.v1.auctions._load_auction", AsyncMock(return_value=auction)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
                    result = await end_auction(1, session=mock_session, admin=admin)

        assert result.status == "UNSOLD"

    async def test_end_auction_wrong_status(self):
        from app.api.v1.auctions import end_auction

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, product_id=1, status=AuctionStatus.DRAFT,
            start_time=now, end_time=now,
            starting_price=1000, current_price=1000, bid_increment=100,
            created_at=now, updated_at=now,
        )

        with patch("app.api.v1.auctions._load_auction", AsyncMock(return_value=auction)):
            with pytest.raises(BadRequestException, match="Cannot end auction with status"):
                await end_auction(1, session=mock_session, admin=admin)

    async def test_cancel_auction_success(self):
        from app.api.v1.auctions import cancel_auction

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, product_id=1, status=AuctionStatus.DRAFT,
            start_time=now, end_time=now,
            starting_price=1000, current_price=1000, bid_increment=100,
            created_at=now, updated_at=now,
        )

        with patch("app.api.v1.auctions._load_auction", AsyncMock(return_value=auction)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
                    result = await cancel_auction(1, session=mock_session, admin=admin)

        assert result.status == "CANCELLED"

    async def test_cancel_auction_not_found(self):
        from app.api.v1.auctions import cancel_auction

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        with patch("app.api.v1.auctions._load_auction", AsyncMock(return_value=None)):
            with pytest.raises(NotFoundException, match="Auction with id 999 not found"):
                await cancel_auction(999, session=mock_session, admin=admin)

    async def test_place_bid_success(self):
        from app.api.v1.auctions import place_bid

        mock_session = AsyncMock()
        user = User(
            id=1, email="u@t.com", first_name="U", last_name="U",
            role=UserRole.USER, is_active=True, is_verified=True,
        )

        auction = Auction(
            id=1, status=AuctionStatus.LIVE,
            current_price=1000, bid_increment=100,
            start_time=datetime.now(timezone.utc) - timedelta(hours=1),
            end_time=datetime.now(timezone.utc) + timedelta(hours=1),
        )

        mock_bid = Bid(
            id=1, auction_id=1, user_id=1, amount=1100,
            created_at=datetime.now(timezone.utc),
        )

        mock_highest_result = MagicMock()
        mock_highest_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_highest_result)
        mock_session.scalar.return_value = 1

        with patch("app.api.v1.auctions.check_bid_rate", AsyncMock(return_value=(True, None))):
            with patch("app.api.v1.auctions._load_auction_for_update", AsyncMock(return_value=auction)):
                with patch("app.repositories.BaseRepository.create", AsyncMock(return_value=mock_bid)):
                    with patch("app.websocket.manager.manager.broadcast", AsyncMock()):
                        body = PlaceBidRequest(amount=1100)
                        result = await place_bid(1, body, session=mock_session, user=user)

        assert result.amount == 1100
        assert result.auction_id == 1

    async def test_place_bid_rate_limit(self):
        from app.api.v1.auctions import place_bid

        mock_session = AsyncMock()
        user = User(
            id=2, email="u2@t.com", first_name="U", last_name="U",
            role=UserRole.USER, is_active=True, is_verified=True,
        )

        auction = Auction(id=1, status=AuctionStatus.LIVE)

        with patch("app.api.v1.auctions.check_bid_rate", AsyncMock(return_value=(False, 60))):
            with patch("app.api.v1.auctions._load_auction_for_update", AsyncMock(return_value=auction)):
                body = PlaceBidRequest(amount=100)
                result = await place_bid(1, body, session=mock_session, user=user)

        assert result.status_code == 429
        assert "rate limit" in result.body.decode().lower()

    async def test_place_bid_wrong_status(self):
        from app.api.v1.auctions import place_bid

        mock_session = AsyncMock()
        user = User(
            id=3, email="u3@t.com", first_name="U", last_name="U",
            role=UserRole.USER, is_active=True, is_verified=True,
        )

        auction = Auction(
            id=1, status=AuctionStatus.DRAFT,
            current_price=1000, bid_increment=100,
            start_time=datetime.now(timezone.utc) - timedelta(hours=1),
            end_time=datetime.now(timezone.utc) + timedelta(hours=1),
        )

        with patch("app.api.v1.auctions.check_bid_rate", AsyncMock(return_value=(True, None))):
            with patch("app.api.v1.auctions._load_auction_for_update", AsyncMock(return_value=auction)):
                body = PlaceBidRequest(amount=1100)
                with pytest.raises(BadRequestException, match="not accepting bids"):
                    await place_bid(1, body, session=mock_session, user=user)


class TestOrders:
    async def test_checkout_success(self):
        from app.api.v1.orders import checkout

        mock_session = AsyncMock()
        user = User(
            id=1, email="u@t.com", first_name="U", last_name="U",
            role=UserRole.USER, is_active=True, is_verified=True,
        )

        mock_auction_result = MagicMock()
        mock_auction_result.scalar_one_or_none.return_value = Auction(
            id=1, status=AuctionStatus.SOLD, winner_user_id=1,
            current_price=5000,
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            starting_price=5000, bid_increment=100,
        )

        mock_order_result = MagicMock()
        mock_order_result.scalar_one_or_none.return_value = None

        mock_session.execute = AsyncMock(side_effect=[mock_auction_result, mock_order_result])

        mock_order = Order(
            id=1, user_id=1, auction_id=1,
            fulfillment_type="SHIPPING",
            status=OrderStatus.PAYMENT_PENDING,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        body = CheckoutRequest(auction_id=1, fulfillment_type="SHIPPING")

        with patch("app.repositories.BaseRepository.create", AsyncMock(return_value=mock_order)):
            with patch("app.api.v1.orders._load_order", AsyncMock(return_value=mock_order)):
                result = await checkout(body, session=mock_session, user=user)

        assert result.id == 1
        assert result.status == "PAYMENT_PENDING"
        assert result.total == 5400
        mock_session.commit.assert_called_once()

    async def test_checkout_auction_not_sold(self):
        from app.api.v1.orders import checkout

        mock_session = AsyncMock()
        user = User(
            id=1, email="u@t.com", first_name="U", last_name="U",
            role=UserRole.USER, is_active=True, is_verified=True,
        )

        mock_auction_result = MagicMock()
        mock_auction_result.scalar_one_or_none.return_value = Auction(
            id=1, status=AuctionStatus.LIVE, winner_user_id=1,
            current_price=5000,
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            starting_price=5000, bid_increment=100,
        )

        mock_session.execute = AsyncMock(return_value=mock_auction_result)

        body = CheckoutRequest(auction_id=1, fulfillment_type="SHIPPING")

        with pytest.raises(BadRequestException, match="SOLD status"):
            await checkout(body, session=mock_session, user=user)

    async def test_checkout_not_winner(self):
        from app.api.v1.orders import checkout
        from app.core.exceptions import ForbiddenException

        mock_session = AsyncMock()
        user = User(
            id=1, email="u@t.com", first_name="U", last_name="U",
            role=UserRole.USER, is_active=True, is_verified=True,
        )

        mock_auction_result = MagicMock()
        mock_auction_result.scalar_one_or_none.return_value = Auction(
            id=1, status=AuctionStatus.SOLD, winner_user_id=2,
            current_price=5000,
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            starting_price=5000, bid_increment=100,
        )

        mock_session.execute = AsyncMock(return_value=mock_auction_result)

        body = CheckoutRequest(auction_id=1, fulfillment_type="SHIPPING")

        with pytest.raises(ForbiddenException, match="winning bidder"):
            await checkout(body, session=mock_session, user=user)

    async def test_checkout_already_exists(self):
        from app.api.v1.orders import checkout

        mock_session = AsyncMock()
        user = User(
            id=1, email="u@t.com", first_name="U", last_name="U",
            role=UserRole.USER, is_active=True, is_verified=True,
        )

        mock_auction_result = MagicMock()
        mock_auction_result.scalar_one_or_none.return_value = Auction(
            id=1, status=AuctionStatus.SOLD, winner_user_id=1,
            current_price=5000,
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            starting_price=5000, bid_increment=100,
        )

        mock_order_result = MagicMock()
        mock_order_result.scalar_one_or_none.return_value = Order(id=1)

        mock_session.execute = AsyncMock(side_effect=[mock_auction_result, mock_order_result])

        body = CheckoutRequest(auction_id=1, fulfillment_type="SHIPPING")

        with pytest.raises(ConflictException, match="already exists"):
            await checkout(body, session=mock_session, user=user)

    async def test_update_order_status_transition(self):
        from app.api.v1.orders import update_order

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        order = Order(
            id=1, user_id=1, auction_id=1,
            fulfillment_type="SHIPPING",
            status=OrderStatus.PAYMENT_PENDING,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        body = OrderUpdateRequest(status="PAID")

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with patch("app.api.v1.admin.log_audit", AsyncMock()):
                result = await update_order(1, body, session=mock_session, admin=admin)

        assert result.status == "PAID"
        mock_session.commit.assert_called_once()

    async def test_update_order_invalid_transition(self):
        from app.api.v1.orders import update_order

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        order = Order(
            id=1, user_id=1, auction_id=1,
            fulfillment_type="SHIPPING",
            status=OrderStatus.PAYMENT_PENDING,
            subtotal=5000, shipping_fee=0, tax=400, total=5400,
        )

        body = OrderUpdateRequest(status="SHIPPED")

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=order)):
            with pytest.raises(BadRequestException, match="Cannot transition"):
                await update_order(1, body, session=mock_session, admin=admin)

    async def test_update_order_not_found(self):
        from app.api.v1.orders import update_order

        mock_session = AsyncMock()
        admin = User(
            id=1, email="a@t.com", first_name="A", last_name="U",
            role=UserRole.ADMIN, is_active=True, is_verified=True,
        )

        body = OrderUpdateRequest(status="PAID")

        with patch("app.api.v1.orders._load_order", AsyncMock(return_value=None)):
            with pytest.raises(NotFoundException, match="Order with id 999 not found"):
                await update_order(999, body, session=mock_session, admin=admin)
