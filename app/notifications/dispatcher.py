from app.notifications.event_models import (
    DeliveryChannel,
    DeliveryResult,
    DeliveryStatus,
    OutboundEvent,
)
from app.notifications.firebase import FirebaseChannel
from app.notifications.registry import ws_registry
from app.notifications.repository import notification_logs_repo
from app.notifications.websocket import WebSocketChannel
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ResponseDispatcher:
    def __init__(self) -> None:
        self._ws = WebSocketChannel()
        self._fcm = FirebaseChannel()

    async def send(self, user_id: str, event: OutboundEvent) -> DeliveryResult:
        channel = DeliveryChannel.NONE
        status = DeliveryStatus.SKIPPED
        error: str | None = None
        success = False

        if ws_registry.is_online(user_id):
            channel = DeliveryChannel.WEBSOCKET
            ok, err = await self._ws.send(user_id, event)
            success = ok
            error = err
            status = DeliveryStatus.SENT if ok else DeliveryStatus.FAILED
            if not ok:
                channel = DeliveryChannel.FIREBASE
                ok, err = await self._fcm.send(user_id, event)
                success = ok
                error = err
                status = DeliveryStatus.SENT if ok else DeliveryStatus.FAILED
        else:
            channel = DeliveryChannel.FIREBASE
            ok, err = await self._fcm.send(user_id, event)
            success = ok
            error = err
            status = DeliveryStatus.SENT if ok else DeliveryStatus.FAILED

        log = await notification_logs_repo.create_log(
            user_id=user_id,
            event_type=event.event_type.value,
            channel=channel.value,
            status=status.value,
            error=error,
            payload=event.to_wire_dict(),
        )

        result = DeliveryResult(
            channel=channel,
            status=status,
            notification_id=log.get("notification_id"),
            error=error,
            success=success,
        )
        logger.info(
            "dispatch_complete",
            user_id=user_id,
            channel=channel.value,
            status=status.value,
            success=success,
        )
        return result


response_dispatcher = ResponseDispatcher()
