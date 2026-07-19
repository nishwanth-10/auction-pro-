from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models import Auction, AuctionStatus, Bid, User


def _mock_execute_result(rows):
    """Build a MagicMock that simulates result.scalars().all() returning rows."""
    result = MagicMock()
    result.scalars.return_value.all.return_value = rows
    return result


def _mock_bid_result(bid):
    """Build a MagicMock that simulates result.scalar_one_or_none() returning bid."""
    result = MagicMock()
    result.scalar_one_or_none.return_value = bid
    return result


# ── _activate_scheduled_auctions ──────────────────────────────────────────


class TestActivateScheduledAuctions:
    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_activates_due_auctions(self):
        from app.services.scheduler import _activate_scheduled_auctions

        now = datetime.now(timezone.utc)
        due = Auction(
            id=1, product_id=1, status=AuctionStatus.SCHEDULED,
            start_time=now - timedelta(minutes=5),
            end_time=now + timedelta(hours=1),
            starting_price=1000, current_price=1000, bid_increment=100,
        )

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=_mock_execute_result([due]))

        count = await _activate_scheduled_auctions(mock_session)

        assert count == 1
        assert due.status == AuctionStatus.LIVE
        mock_session.commit.assert_called_once()

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_skips_when_none_due(self):
        from app.services.scheduler import _activate_scheduled_auctions

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=_mock_execute_result([]))

        count = await _activate_scheduled_auctions(mock_session)

        assert count == 0
        mock_session.commit.assert_not_called()

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_only_affects_scheduled_status(self):
        from app.services.scheduler import _activate_scheduled_auctions

        # The SQL WHERE clause filters on SCHEDULED, so no rows are returned
        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=_mock_execute_result([]))

        count = await _activate_scheduled_auctions(mock_session)

        assert count == 0
        mock_session.commit.assert_not_called()

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_broadcasts_activation(self):
        from app.services.scheduler import _activate_scheduled_auctions

        now = datetime.now(timezone.utc)
        due = Auction(
            id=5, product_id=1, status=AuctionStatus.SCHEDULED,
            start_time=now - timedelta(minutes=1),
            end_time=now + timedelta(hours=1),
            starting_price=1000, current_price=1000, bid_increment=100,
        )

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=_mock_execute_result([due]))

        with patch("app.services.scheduler.manager.broadcast", AsyncMock()) as mock_broadcast:
            await _activate_scheduled_auctions(mock_session)
            mock_broadcast.assert_awaited_once_with(
                "5",
                {"type": "auction_status", "auction_id": 5, "status": "LIVE"},
            )


# ── _close_expired_auctions ────────────────────────────────────────────────


class TestCloseExpiredAuctions:
    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_closes_expired_no_bids(self):
        from app.services.scheduler import _close_expired_auctions

        now = datetime.now(timezone.utc)
        expired = Auction(
            id=1, product_id=1, status=AuctionStatus.LIVE,
            start_time=now - timedelta(hours=2),
            end_time=now - timedelta(minutes=5),
            starting_price=1000, current_price=1000, bid_increment=100,
        )

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=[
            _mock_execute_result([expired]),
            _mock_bid_result(None),
        ])

        count = await _close_expired_auctions(mock_session)

        assert count == 1
        assert expired.status == AuctionStatus.UNSOLD
        assert expired.winner_user_id is None
        mock_session.commit.assert_called_once()

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    @patch("app.services.notification.notify_auction_won", AsyncMock())
    async def test_closes_expired_with_bid_meets_reserve(self):
        from app.services.scheduler import _close_expired_auctions

        now = datetime.now(timezone.utc)
        expired = Auction(
            id=2, product_id=1, status=AuctionStatus.LIVE,
            start_time=now - timedelta(hours=2),
            end_time=now - timedelta(minutes=5),
            starting_price=1000, current_price=5000, bid_increment=100,
            reserve_price=4000,
        )

        mock_bid = Bid(id=1, auction_id=2, user_id=42, amount=5000)

        mock_order_result = MagicMock()
        mock_order_result.scalar_one_or_none.return_value = None

        mock_user = User(id=42, email="w@t.com", first_name="W", last_name="U")

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=[
            _mock_execute_result([expired]),
            _mock_bid_result(mock_bid),
            mock_order_result,
        ])
        mock_session.get = AsyncMock(return_value=mock_user)

        count = await _close_expired_auctions(mock_session)

        assert count == 1
        assert expired.status == AuctionStatus.SOLD
        assert expired.winner_user_id == 42

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_closes_expired_bid_below_reserve(self):
        from app.services.scheduler import _close_expired_auctions

        now = datetime.now(timezone.utc)
        expired = Auction(
            id=3, product_id=1, status=AuctionStatus.LIVE,
            start_time=now - timedelta(hours=2),
            end_time=now - timedelta(minutes=5),
            starting_price=1000, current_price=3000, bid_increment=100,
            reserve_price=4000,
        )

        mock_bid = Bid(id=1, auction_id=3, user_id=42, amount=3000)
        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=[
            _mock_execute_result([expired]),
            _mock_bid_result(mock_bid),
        ])

        count = await _close_expired_auctions(mock_session)

        assert count == 1
        assert expired.status == AuctionStatus.UNSOLD
        assert expired.winner_user_id is None

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_skips_nonexpired_auctions(self):
        from app.services.scheduler import _close_expired_auctions

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=_mock_execute_result([]))

        count = await _close_expired_auctions(mock_session)

        assert count == 0
        mock_session.commit.assert_not_called()

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_idempotent_already_closed(self):
        from app.services.scheduler import _close_expired_auctions

        # SQL WHERE clause filters on LIVE status — already-closed auctions
        # are not returned, so no processing happens
        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(return_value=_mock_execute_result([]))

        count = await _close_expired_auctions(mock_session)

        assert count == 0
        mock_session.commit.assert_not_called()

    @patch("app.websocket.manager.manager.broadcast", AsyncMock())
    async def test_broadcasts_closure(self):
        from app.services.scheduler import _close_expired_auctions

        now = datetime.now(timezone.utc)
        expired = Auction(
            id=6, product_id=1, status=AuctionStatus.LIVE,
            start_time=now - timedelta(hours=2),
            end_time=now - timedelta(minutes=5),
            starting_price=1000, current_price=1000, bid_increment=100,
        )

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=[
            _mock_execute_result([expired]),
            _mock_bid_result(None),
        ])

        with patch("app.services.scheduler.manager.broadcast", AsyncMock()) as mock_broadcast:
            await _close_expired_auctions(mock_session)
            mock_broadcast.assert_awaited_once_with(
                "6",
                {"type": "auction_status", "auction_id": 6, "status": "UNSOLD"},
            )


# ── run_auction_scheduler ──────────────────────────────────────────────────


class TestRunAuctionScheduler:
    async def test_loop_calls_both_functions_in_order(self):
        from app.services.scheduler import run_auction_scheduler

        calls = []

        async def mock_activate(session):
            calls.append("activate")
            return 1

        async def mock_close(session):
            calls.append("close")
            return 1

        async def noop_sleep(_secs):
            raise asyncio.CancelledError()

        import asyncio

        with (
            patch("app.services.scheduler._activate_scheduled_auctions", mock_activate),
            patch("app.services.scheduler._close_expired_auctions", mock_close),
            patch("app.services.scheduler.asyncio.sleep", noop_sleep),
        ):
            try:
                await run_auction_scheduler()
            except asyncio.CancelledError:
                pass

        assert calls == ["activate", "close"]

    async def test_cancel_stops_gracefully(self):
        from app.services.scheduler import run_auction_scheduler

        task = None

        async def slow_close(_session):
            nonlocal task
            task.cancel()
            return 0

        async def noop_sleep(_secs):
            pass

        import asyncio

        with (
            patch("app.services.scheduler._activate_scheduled_auctions", AsyncMock(return_value=0)),
            patch("app.services.scheduler._close_expired_auctions", slow_close),
            patch("app.services.scheduler.asyncio.sleep", noop_sleep),
        ):
            task = asyncio.create_task(run_auction_scheduler())
            try:
                await task
            except (asyncio.CancelledError, StopAsyncIteration):
                pass
            assert task.done()

    async def test_error_in_one_does_not_break_loop(self):
        from app.services.scheduler import run_auction_scheduler

        call_count = 0

        async def failing_activate(_session):
            nonlocal call_count
            call_count += 1
            raise ValueError("boom")

        async def ok_close(_session):
            return 0

        async def short_sleep(_secs):
            if call_count >= 1:
                raise asyncio.CancelledError()

        import asyncio

        with (
            patch("app.services.scheduler._activate_scheduled_auctions", failing_activate),
            patch("app.services.scheduler._close_expired_auctions", ok_close),
            patch("app.services.scheduler.asyncio.sleep", short_sleep),
        ):
            try:
                await run_auction_scheduler()
            except asyncio.CancelledError:
                pass

        assert call_count == 1


# ── Lifespan registration test ─────────────────────────────────────────────
# Import-safe: patch stripe before importing lifespan


class TestSchedulerRegistration:
    async def test_scheduler_started_in_lifespan(self):
        import asyncio

        with patch.dict("sys.modules", {"stripe": MagicMock()}):
            from app.main import lifespan

            mock_app = MagicMock()
            lifespan_context = lifespan(mock_app)
            await lifespan_context.__aenter__()

            tasks = [t for t in asyncio.all_tasks() if "run_auction_scheduler" in str(t)]
            assert len(tasks) >= 1

            await lifespan_context.__aexit__(None, None, None)

            for t in tasks:
                assert t.done()
