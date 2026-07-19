from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.websocket.manager import manager


@pytest.fixture(autouse=True)
def clear_rooms():
    manager._rooms.clear()


@pytest.fixture
def app() -> FastAPI:
    from app.main import app as real_app
    return real_app


@pytest.fixture
async def async_client(app: FastAPI):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


class TestBroadcastAfterBid:
    async def test_broadcast_includes_bid_fields(self):
        ws1 = AsyncMock()
        ws2 = AsyncMock()
        await manager.connect("42", ws1)
        await manager.connect("42", ws2)

        msg = {
            "type": "bid_accepted",
            "auction_id": 42,
            "bid": {"id": 1, "user_id": 5, "amount": 2500, "created_at": "2026-07-16T12:00:00"},
            "current_price": 2500,
            "end_time": "2026-07-16T13:00:00",
            "extended": False,
            "bid_count": 3,
        }
        await manager.broadcast("42", msg)

        ws1.send_json.assert_awaited_once_with(msg)
        ws2.send_json.assert_awaited_once_with(msg)

    async def test_broadcast_only_to_auction_room(self):
        ws_auction = AsyncMock()
        ws_other = AsyncMock()
        await manager.connect("42", ws_auction)
        await manager.connect("99", ws_other)

        msg = {"type": "bid_accepted", "auction_id": 42}
        await manager.broadcast("42", msg)

        ws_auction.send_json.assert_awaited_once_with(msg)
        ws_other.send_json.assert_not_awaited()

    async def test_outbid_sent_to_user_room(self):
        ws_user = AsyncMock()
        await manager.connect("user:5", ws_user)

        msg = {
            "type": "outbid",
            "auction_id": 42,
            "new_high_bidder": 3,
            "new_amount": 3000,
        }
        await manager.broadcast("user:5", msg)

        ws_user.send_json.assert_awaited_once_with(msg)

    async def test_auction_status_broadcast(self):
        ws = AsyncMock()
        await manager.connect("42", ws)

        msg = {"type": "auction_status", "auction_id": 42, "status": "LIVE"}
        await manager.broadcast("42", msg)

        ws.send_json.assert_awaited_once_with(msg)

    async def test_cleanup_disconnected_clients(self):
        ws_good = AsyncMock()
        ws_stale = AsyncMock()
        ws_stale.send_json = AsyncMock(side_effect=Exception("gone"))
        await manager.connect("42", ws_good)
        await manager.connect("42", ws_stale)

        await manager.broadcast("42", {"type": "bid_accepted"})

        assert ws_stale not in manager._rooms["42"]
        assert ws_good in manager._rooms["42"]

    async def test_user_receives_both_auction_and_outbid(self):
        ws = AsyncMock()
        await manager.connect("42", ws)
        await manager.connect("user:5", ws)

        await manager.broadcast("42", {"type": "bid_accepted", "auction_id": 42})
        await manager.broadcast("user:5", {"type": "outbid", "auction_id": 42})

        assert ws.send_json.await_count == 2

    async def test_disconnect_from_all_rooms(self):
        ws = AsyncMock()
        await manager.connect("42", ws)
        await manager.connect("user:5", ws)

        manager.disconnect("42", ws)
        manager.disconnect("user:5", ws)

        assert "42" not in manager._rooms
        assert "user:5" not in manager._rooms
