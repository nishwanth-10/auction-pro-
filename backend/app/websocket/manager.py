from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = {}

    async def connect(self, room: str, websocket: WebSocket) -> None:
        await websocket.accept()
        if room not in self._rooms:
            self._rooms[room] = set()
        self._rooms[room].add(websocket)

    def disconnect(self, room: str, websocket: WebSocket) -> None:
        if room in self._rooms:
            self._rooms[room].discard(websocket)
            if not self._rooms[room]:
                del self._rooms[room]

    async def broadcast(self, room: str, message: dict) -> None:
        if room not in self._rooms:
            return
        stale = set()
        for ws in self._rooms[room]:
            try:
                await ws.send_json(message)
            except Exception:
                stale.add(ws)
        for ws in stale:
            self._rooms[room].discard(ws)
        if self._rooms[room] and not stale:
            return
        if room in self._rooms and not self._rooms[room]:
            del self._rooms[room]


manager = ConnectionManager()
