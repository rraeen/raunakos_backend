from typing import Any

from app.notifications.dispatcher import response_dispatcher
from app.notifications.event_models import DeliveryResult, OutboundEvent, OutboundEventType
from app.utils.logging import get_logger

logger = get_logger(__name__)


class NotificationService:
    async def dispatch(self, event: OutboundEvent) -> DeliveryResult:
        return await response_dispatcher.send(event.user_id, event)

    async def notify_assistant_message(
        self,
        *,
        user_id: str,
        message: str,
        conversation_id: str | None = None,
        speak: bool = True,
        metadata: dict[str, Any] | None = None,
    ) -> DeliveryResult:
        event = OutboundEvent(
            event_type=OutboundEventType.ASSISTANT_MESSAGE,
            user_id=user_id,
            conversation_id=conversation_id,
            message=message,
            speak=speak,
            metadata=metadata or {},
        )
        return await self.dispatch(event)

    async def notify_reminder(
        self,
        *,
        user_id: str,
        message: str,
        conversation_id: str | None = None,
        speak: bool = True,
        metadata: dict[str, Any] | None = None,
    ) -> DeliveryResult:
        event = OutboundEvent(
            event_type=OutboundEventType.REMINDER,
            user_id=user_id,
            conversation_id=conversation_id,
            message=message,
            speak=speak,
            metadata=metadata or {},
        )
        return await self.dispatch(event)

    async def notify_tool_result(
        self,
        *,
        user_id: str,
        message: str,
        conversation_id: str | None = None,
        speak: bool = False,
        metadata: dict[str, Any] | None = None,
    ) -> DeliveryResult:
        event = OutboundEvent(
            event_type=OutboundEventType.TOOL_RESULT,
            user_id=user_id,
            conversation_id=conversation_id,
            message=message,
            speak=speak,
            metadata=metadata or {},
        )
        return await self.dispatch(event)

    async def notify_raw(self, event: OutboundEvent) -> DeliveryResult:
        return await self.dispatch(event)

    async def dispatch_outbound(
        self,
        *,
        user_id: str,
        message: str,
        conversation_id: str | None = None,
        event_type: OutboundEventType = OutboundEventType.ASSISTANT_MESSAGE,
        speak: bool = True,
        metadata: dict[str, Any] | None = None,
    ) -> DeliveryResult | None:
        """Best-effort dispatch used by the runtime (errors are swallowed)."""
        try:
            event = OutboundEvent(
                event_type=event_type,
                user_id=user_id,
                conversation_id=conversation_id,
                message=message,
                speak=speak,
                metadata=metadata or {},
            )
            return await self.dispatch(event)
        except Exception as exc:
            logger.exception("outbound_dispatch_failed", user_id=user_id, error=str(exc))
            return None


notification_service = NotificationService()
