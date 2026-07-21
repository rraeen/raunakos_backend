from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class OutboundEventType(StrEnum):
    ASSISTANT_MESSAGE = "assistant_message"
    REMINDER = "reminder"
    NOTIFICATION = "notification"
    TOOL_RESULT = "tool_result"
    TASK_COMPLETED = "task_completed"
    SYSTEM = "system"
    TYPING = "typing"
    ERROR = "error"


class OutboundEvent(BaseModel):
    event_type: OutboundEventType
    user_id: str
    conversation_id: str | None = None
    message: str
    speak: bool = False
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = Field(default_factory=dict)

    def to_wire_dict(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type.value,
            "user_id": self.user_id,
            "conversation_id": self.conversation_id,
            "message": self.message,
            "speak": self.speak,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }

    def to_fcm_data(self) -> dict[str, str]:
        """FCM data payloads must be string key/value pairs."""
        import json

        return {
            "event_type": self.event_type.value,
            "user_id": self.user_id,
            "conversation_id": self.conversation_id or "",
            "message": self.message,
            "speak": "true" if self.speak else "false",
            "timestamp": self.timestamp.isoformat(),
            "metadata": json.dumps(self.metadata),
        }


class DeliveryChannel(StrEnum):
    WEBSOCKET = "websocket"
    FIREBASE = "firebase"
    NONE = "none"


class DeliveryStatus(StrEnum):
    SENT = "sent"
    FAILED = "failed"
    SKIPPED = "skipped"


class DeliveryResult(BaseModel):
    channel: DeliveryChannel
    status: DeliveryStatus
    notification_id: str | None = None
    error: str | None = None
    success: bool = False
