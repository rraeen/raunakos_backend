from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.notifications.event_models import OutboundEvent, OutboundEventType
from app.notifications.service import notification_service
from app.utils.responses import success_response

router = APIRouter(prefix="/notifications", tags=["notifications"])


class TestMessageRequest(BaseModel):
    text: str = Field(min_length=1)
    speak: bool = True
    conversation_id: str | None = None


class TestReminderRequest(BaseModel):
    text: str = Field(default="This is a test reminder.")
    speak: bool = True
    conversation_id: str | None = None


class TestToolRequest(BaseModel):
    text: str = Field(default="Tool completed successfully.")
    speak: bool = False
    conversation_id: str | None = None


class TestSimpleRequest(BaseModel):
    message: str = Field(min_length=1)
    speak: bool = True
    conversation_id: str | None = None


class TestRawEventRequest(BaseModel):
    event_type: OutboundEventType = OutboundEventType.NOTIFICATION
    message: str = Field(min_length=1)
    speak: bool = False
    conversation_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


def _delivery_payload(result) -> dict[str, Any]:
    return {
        "channel": result.channel.value,
        "status": result.status.value,
        "notification_id": result.notification_id,
        "success": result.success,
        "error": result.error,
    }


@router.post("/test")
async def test_simple(
    payload: TestSimpleRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    result = await notification_service.notify_assistant_message(
        user_id=str(user["_id"]),
        message=payload.message,
        conversation_id=payload.conversation_id,
        speak=payload.speak,
    )
    return success_response(_delivery_payload(result))


@router.post("/test/message")
async def test_message(
    payload: TestMessageRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    result = await notification_service.notify_assistant_message(
        user_id=str(user["_id"]),
        message=payload.text,
        conversation_id=payload.conversation_id,
        speak=payload.speak,
    )
    return success_response(_delivery_payload(result))


@router.post("/test/reminder")
async def test_reminder(
    payload: TestReminderRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    result = await notification_service.notify_reminder(
        user_id=str(user["_id"]),
        message=payload.text,
        conversation_id=payload.conversation_id,
        speak=payload.speak,
    )
    return success_response(_delivery_payload(result))


@router.post("/test/tool")
async def test_tool(
    payload: TestToolRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    result = await notification_service.notify_tool_result(
        user_id=str(user["_id"]),
        message=payload.text,
        conversation_id=payload.conversation_id,
        speak=payload.speak,
    )
    return success_response(_delivery_payload(result))


@router.post("/test/event")
async def test_event(
    payload: TestRawEventRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    event = OutboundEvent(
        event_type=payload.event_type,
        user_id=str(user["_id"]),
        conversation_id=payload.conversation_id,
        message=payload.message,
        speak=payload.speak,
        metadata=payload.metadata,
    )
    result = await notification_service.notify_raw(event)
    return success_response(_delivery_payload(result))
