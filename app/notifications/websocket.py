from app.notifications.event_models import OutboundEvent
from app.notifications.registry import ws_registry
from app.utils.logging import get_logger

logger = get_logger(__name__)


class WebSocketChannel:
    async def send(self, user_id: str, event: OutboundEvent) -> tuple[bool, str | None]:
        if not ws_registry.is_online(user_id):
            return False, "user_offline"
        payload = event.to_wire_dict()
        # Wrap so Android can distinguish transport frames from chat stream chunks
        frame = {"type": "outbound_event", **payload}
        sent = await ws_registry.send(user_id, frame)
        if sent <= 0:
            return False, "no_active_sockets"
        logger.info("ws_channel_sent", user_id=user_id, sockets=sent)
        return True, None
