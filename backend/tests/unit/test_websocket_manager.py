from unittest.mock import AsyncMock, MagicMock

import pytest

from app.websocket.manager import ConnectionManager


@pytest.fixture
def manager() -> ConnectionManager:
    return ConnectionManager()


@pytest.fixture
def mock_ws() -> MagicMock:
    ws = AsyncMock()
    ws.send_json = AsyncMock()
    return ws


class TestConnect:
    async def test_connect_creates_room(self, manager: ConnectionManager, mock_ws: MagicMock):
        await manager.connect("room1", mock_ws)
        assert "room1" in manager._rooms
        assert mock_ws in manager._rooms["room1"]
        mock_ws.accept.assert_awaited_once()

    async def test_connect_adds_to_existing_room(self, manager: ConnectionManager, mock_ws: MagicMock):
        ws2 = AsyncMock()
        await manager.connect("room1", mock_ws)
        await manager.connect("room1", ws2)
        assert len(manager._rooms["room1"]) == 2

    async def test_connect_multiple_rooms(self, manager: ConnectionManager, mock_ws: MagicMock):
        await manager.connect("room1", mock_ws)
        await manager.connect("room2", mock_ws)
        assert mock_ws in manager._rooms["room1"]
        assert mock_ws in manager._rooms["room2"]


class TestDisconnect:
    async def test_disconnect_removes_from_room(self, manager: ConnectionManager, mock_ws: MagicMock):
        await manager.connect("room1", mock_ws)
        manager.disconnect("room1", mock_ws)
        assert "room1" not in manager._rooms

    async def test_disconnect_only_removes_target(self, manager: ConnectionManager, mock_ws: MagicMock):
        ws2 = AsyncMock()
        await manager.connect("room1", mock_ws)
        await manager.connect("room1", ws2)
        manager.disconnect("room1", mock_ws)
        assert ws2 in manager._rooms["room1"]
        assert mock_ws not in manager._rooms["room1"]

    async def test_disconnect_unknown_room_silent(self, manager: ConnectionManager, mock_ws: MagicMock):
        manager.disconnect("nonexistent", mock_ws)

    async def test_disconnect_from_one_of_multiple_rooms(self, manager: ConnectionManager, mock_ws: MagicMock):
        await manager.connect("room1", mock_ws)
        await manager.connect("room2", mock_ws)
        manager.disconnect("room1", mock_ws)
        assert "room1" not in manager._rooms
        assert mock_ws in manager._rooms["room2"]


class TestBroadcast:
    async def test_broadcast_sends_to_all_in_room(self, manager: ConnectionManager):
        ws1 = AsyncMock()
        ws2 = AsyncMock()
        await manager.connect("room1", ws1)
        await manager.connect("room1", ws2)
        msg = {"type": "test", "data": 42}
        await manager.broadcast("room1", msg)
        ws1.send_json.assert_awaited_once_with(msg)
        ws2.send_json.assert_awaited_once_with(msg)

    async def test_broadcast_empty_room_silent(self, manager: ConnectionManager):
        await manager.broadcast("nonexistent", {"type": "test"})

    async def test_broadcast_cleans_up_stale_connections(self, manager: ConnectionManager, mock_ws: MagicMock):
        stale_ws = AsyncMock()
        stale_ws.send_json = AsyncMock(side_effect=Exception("Connection lost"))
        await manager.connect("room1", mock_ws)
        await manager.connect("room1", stale_ws)
        await manager.broadcast("room1", {"type": "test"})
        assert stale_ws not in manager._rooms["room1"]
        assert mock_ws in manager._rooms["room1"]
        mock_ws.send_json.assert_awaited_once()

    async def test_broadcast_deletes_empty_room_after_all_stale(self, manager: ConnectionManager):
        stale_ws = AsyncMock()
        stale_ws.send_json = AsyncMock(side_effect=Exception("Connection lost"))
        await manager.connect("room1", stale_ws)
        await manager.broadcast("room1", {"type": "test"})
        assert "room1" not in manager._rooms

    async def test_broadcast_does_not_send_to_other_rooms(self, manager: ConnectionManager, mock_ws: MagicMock):
        ws2 = AsyncMock()
        await manager.connect("room1", mock_ws)
        await manager.connect("room2", ws2)
        await manager.broadcast("room1", {"type": "test"})
        mock_ws.send_json.assert_awaited_once()
        ws2.send_json.assert_not_awaited()
