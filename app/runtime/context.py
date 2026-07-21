from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from app.models.documents import EventType


class RuntimeState(StrEnum):
    IDLE = "idle"
    RECEIVE_EVENT = "receive_event"
    BUILD_CONTEXT = "build_context"
    PLAN = "plan"
    EXECUTE = "execute"
    UPDATE_STATE = "update_state"
    RESPOND = "respond"
    SLEEP = "sleep"


class RuntimeEvent(BaseModel):
    event_type: EventType
    user_id: str | None = None
    conversation_id: str | None = None
    message: str | None = None
    task_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class RuntimeContext(BaseModel):
    event: RuntimeEvent
    user: dict[str, Any] | None = None
    conversation: dict[str, Any] | None = None
    messages: list[dict[str, Any]] = Field(default_factory=list)
    memories: list[dict[str, Any]] = Field(default_factory=list)
    pending_tasks: list[dict[str, Any]] = Field(default_factory=list)
    knowledge: list[dict[str, Any]] = Field(default_factory=list)
    available_tools: list[str] = Field(default_factory=list)
    now: datetime = Field(default_factory=lambda: datetime.now(UTC))
    extra: dict[str, Any] = Field(default_factory=dict)


class RuntimeResult(BaseModel):
    response: str
    conversation_id: str | None = None
    actions: list[dict[str, Any]] = Field(default_factory=list)
    task_ids: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
