"""Keeps track of open WebSockets grouped into rooms (a call, a chat thread).

Rooms live in this process's memory, so run the API with ONE uvicorn worker
(the default `uvicorn app.main:app`) or both users won't meet in the same room.
"""
import anyio
from fastapi import WebSocket


class RoomManager:
    def __init__(self) -> None:
        self._rooms: dict[str, dict[int, WebSocket]] = {}

    def members(self, room: str) -> dict[int, WebSocket]:
        return self._rooms.get(room, {})

    def join(self, room: str, user_id: int, websocket: WebSocket) -> WebSocket | None:
        """Add a socket. Returns the user's previous socket in this room, if any."""
        sockets = self._rooms.setdefault(room, {})
        previous = sockets.get(user_id)
        sockets[user_id] = websocket
        return previous

    def leave(self, room: str, user_id: int, websocket: WebSocket) -> None:
        sockets = self._rooms.get(room)
        if sockets and sockets.get(user_id) is websocket:
            del sockets[user_id]
            if not sockets:
                del self._rooms[room]

    async def send_to_others(self, room: str, sender_id: int, payload: dict) -> None:
        for user_id, socket in list(self.members(room).items()):
            if user_id != sender_id:
                await _safe_send(socket, payload)

    async def broadcast(self, room: str, payload: dict) -> None:
        for socket in list(self.members(room).values()):
            await _safe_send(socket, payload)

    def broadcast_from_thread(self, room: str, payload: dict) -> None:
        """Broadcast from a sync (threadpool) request handler."""
        if not self.members(room):
            return
        try:
            anyio.from_thread.run(self.broadcast, room, payload)
        except RuntimeError:
            # Not running inside an anyio worker thread (e.g. a script): skip live push.
            pass


async def _safe_send(socket: WebSocket, payload: dict) -> None:
    try:
        await socket.send_json(payload)
    except Exception:
        pass  # the receiver disconnected; its own handler cleans up


rooms = RoomManager()
