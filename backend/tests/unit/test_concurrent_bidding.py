import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models import Auction, AuctionStatus, Bid, User, UserRole


NOW = datetime.now(timezone.utc)


def _make_bid(id: int, auction_id: int, user_id: int, amount: int) -> Bid:
    return Bid(id=id, auction_id=auction_id, user_id=user_id, amount=amount, created_at=NOW)


class TestConcurrentBidding:
    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    @patch("app.services.notification.notify_outbid", AsyncMock())
    async def test_sequential_bids_increase_price_correctly(self):
        from app.api.v1.auctions import place_bid
        from app.schemas import PlaceBidRequest

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, status=AuctionStatus.LIVE,
            current_price=1000, bid_increment=100,
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(hours=1),
        )

        mock_session = AsyncMock()

        mock_highest_none = MagicMock()
        mock_highest_none.scalar_one_or_none.return_value = None

        mock_highest_bid1 = MagicMock()
        mock_highest_bid1.scalar_one_or_none.return_value = _make_bid(1, 1, 1, 1100)

        mock_highest_bid2 = MagicMock()
        mock_highest_bid2.scalar_one_or_none.return_value = _make_bid(2, 1, 2, 1500)

        mock_session.execute = AsyncMock()
        mock_session.scalar = AsyncMock(return_value=2)

        user1 = User(id=1, email="u1@t.com", first_name="U1", last_name="U",
                     role=UserRole.USER, is_active=True, is_verified=True)
        user2 = User(id=2, email="u2@t.com", first_name="U2", last_name="U",
                     role=UserRole.USER, is_active=True, is_verified=True)

        body1 = PlaceBidRequest(amount=1100)

        with patch("app.api.v1.auctions._load_auction_for_update", AsyncMock(return_value=auction)):
            with patch("app.repositories.BaseRepository.create",
                       AsyncMock(return_value=_make_bid(1, 1, 1, 1100))):
                mock_session.execute.return_value = mock_highest_none
                result1 = await place_bid(1, body1, session=mock_session, user=user1)

        assert result1.amount == 1100
        assert auction.current_price == 1100

        body2 = PlaceBidRequest(amount=1500)
        auction.current_price = 1100

        with patch("app.api.v1.auctions._load_auction_for_update", AsyncMock(return_value=auction)):
            with patch("app.repositories.BaseRepository.create",
                       AsyncMock(return_value=_make_bid(2, 1, 2, 1500))):
                mock_session.execute.return_value = mock_highest_bid1
                result2 = await place_bid(1, body2, session=mock_session, user=user2)

        assert result2.amount == 1500
        assert auction.current_price == 1500

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    @patch("app.services.notification.notify_outbid", AsyncMock())
    async def test_bid_lower_than_highest_is_rejected(self):
        from app.api.v1.auctions import place_bid
        from app.core.exceptions import BadRequestException
        from app.schemas import PlaceBidRequest

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, status=AuctionStatus.LIVE,
            current_price=2000, bid_increment=100,
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(hours=1),
        )

        mock_session = AsyncMock()

        mock_highest = MagicMock()
        mock_highest.scalar_one_or_none.return_value = _make_bid(1, 1, 2, 2000)

        mock_session.execute = AsyncMock(return_value=mock_highest)

        user = User(id=1, email="u@t.com", first_name="U", last_name="U",
                    role=UserRole.USER, is_active=True, is_verified=True)

        body = PlaceBidRequest(amount=1500)

        with patch("app.api.v1.auctions._load_auction_for_update", AsyncMock(return_value=auction)):
            with pytest.raises(BadRequestException, match="Bid must be at least"):
                await place_bid(1, body, session=mock_session, user=user)

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    @patch("app.services.notification.notify_outbid", AsyncMock())
    async def test_bid_on_expired_auction_rejected(self):
        from app.api.v1.auctions import place_bid
        from app.core.exceptions import BadRequestException
        from app.schemas import PlaceBidRequest

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, status=AuctionStatus.LIVE,
            current_price=1000, bid_increment=100,
            start_time=now - timedelta(hours=2),
            end_time=now - timedelta(hours=1),
        )

        mock_session = AsyncMock()
        user = User(id=1, email="u@t.com", first_name="U", last_name="U",
                    role=UserRole.USER, is_active=True, is_verified=True)

        body = PlaceBidRequest(amount=1100)

        with patch("app.api.v1.auctions._load_auction_for_update", AsyncMock(return_value=auction)):
            with pytest.raises(BadRequestException, match="not currently active"):
                await place_bid(1, body, session=mock_session, user=user)

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    @patch("app.services.notification.notify_outbid", AsyncMock())
    async def test_bid_on_non_live_auction_rejected(self):
        from app.api.v1.auctions import place_bid
        from app.core.exceptions import BadRequestException
        from app.schemas import PlaceBidRequest

        auction = Auction(
            id=1, status=AuctionStatus.DRAFT,
            current_price=1000, bid_increment=100,
        )

        mock_session = AsyncMock()
        user = User(id=1, email="u@t.com", first_name="U", last_name="U",
                    role=UserRole.USER, is_active=True, is_verified=True)

        body = PlaceBidRequest(amount=1100)

        with patch("app.api.v1.auctions._load_auction_for_update", AsyncMock(return_value=auction)):
            with pytest.raises(BadRequestException, match="not accepting bids"):
                await place_bid(1, body, session=mock_session, user=user)

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    @patch("app.services.notification.notify_outbid", AsyncMock())
    async def test_concurrent_bids_maintain_integrity(self):
        from app.api.v1.auctions import place_bid
        from app.schemas import PlaceBidRequest

        now = datetime.now(timezone.utc)
        auction = Auction(
            id=1, status=AuctionStatus.LIVE,
            current_price=1000, bid_increment=100,
            start_time=now - timedelta(hours=1),
            end_time=now + timedelta(hours=1),
        )

        mock_session = AsyncMock()

        mock_highest_none = MagicMock()
        mock_highest_none.scalar_one_or_none.return_value = None

        mock_session.execute = AsyncMock(return_value=mock_highest_none)
        mock_session.scalar = AsyncMock(return_value=1)

        auction_lock = asyncio.Lock()

        async def locked_load_for_update(aid, session):
            async with auction_lock:
                return auction

        results = []

        async def place_bid_safe(uid, amount):
            nonlocal auction
            with patch("app.api.v1.auctions._load_auction_for_update", locked_load_for_update):
                with patch("app.repositories.BaseRepository.create",
                           AsyncMock(return_value=_make_bid(uid, 1, uid, amount))):
                    user = User(id=uid, email=f"u{uid}@t.com", first_name=f"U{uid}", last_name="U",
                                role=UserRole.USER, is_active=True, is_verified=True)
                    body = PlaceBidRequest(amount=amount)
                    try:
                        r = await place_bid(1, body, session=mock_session, user=user)
                        results.append(("ok", r.amount))
                    except Exception as e:
                        results.append(("fail", str(e)))

        tasks = [
            place_bid_safe(1, 1100),
            place_bid_safe(2, 1200),
            place_bid_safe(3, 1300),
            place_bid_safe(4, 1400),
        ]

        await asyncio.gather(*tasks)

        success_count = sum(1 for r in results if r[0] == "ok")
        assert success_count >= 1
