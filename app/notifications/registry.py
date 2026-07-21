from fastapi import WebSocket

from app.utils.logging import get_logger

logger = get_logger(__name__)


class WebSocketRegistry:
    """In-memory map of user_id -> set of active WebSocket connections."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = {}

    def connect(self, user_id: str, websocket: WebSocket) -> None:
        self._connections.setdefault(user_id, set()).add(websocket)
        logger.info("ws_registry_connect", user_id=user_id, count=len(self._connections[user_id]))

    def disconnect(self, user_id: str, websocket: WebSocket) -> None:
        sockets = self._connections.get(user_id)
        if not sockets:
            return
        sockets.discard(websocket)
        if not sockets:
            self._connections.pop(user_id, None)
        logger.info(
            "ws_registry_disconnect",
            user_id=user_id,
            count=len(self._connections.get(user_id, set())),
        )

    def is_online(self, user_id: str) -> bool:
        return bool(self._connections.get(user_id))

    async def send(self, user_id: str, payload: dict) -> int:
        sockets = list(self._connections.get(user_id, set()))
        sent = 0
        dead: list[WebSocket] = []
        for ws in sockets:
            try:
                await ws.send_json(payload)
                sent += 1
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(user_id, ws)
        return sent

    async def broadcast(self, payload: dict) -> int:
        total = 0
        for user_id in list(self._connections.keys()):
            total += await self.send(user_id, payload)
        return total


ws_registry = WebSocketRegistry()
