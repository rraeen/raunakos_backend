from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import Field

from app.models.common import AppBaseModel


class UserPreferences(AppBaseModel):
    language: str = "en"
    timezone: str = "UTC"


class UserDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    email: str
    name: str
    password_hash: str
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    timezone: str = "UTC"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ConversationStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class ConversationDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    conversation_id: str
    user_id: str
    title: str = "New conversation"
    status: ConversationStatus = ConversationStatus.ACTIVE
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class MessageDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    message_id: str
    conversation_id: str
    role: MessageRole
    content: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MemoryType(StrEnum):
    SEMANTIC = "semantic"
    EPISODIC = "episodic"
    LONG_TERM = "long_term"


class MemoryDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    memory_id: str
    user_id: str
    type: MemoryType
    content: str
    embedding: list[float] | None = None
    importance_score: float = 0.5
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TaskStatus(StrEnum):
    CREATED = "created"
    SCHEDULED = "scheduled"
    WAITING = "waiting"
    WOKEN = "woken"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"


class TaskDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    task_id: str
    user_id: str
    task_type: str
    wake_at: datetime
    status: TaskStatus = TaskStatus.SCHEDULED
    priority: int = 0
    prompt: str = ""
    conversation_id: str | None = None
    memory_reference: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    retry_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AgentStateDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    user_id: str
    active_workflow: str | None = None
    execution_status: str = "idle"
    current_goal: str | None = None
    session_variables: dict[str, Any] = Field(default_factory=dict)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class KnowledgeDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    knowledge_id: str
    user_id: str
    title: str
    content: str
    source: str | None = None
    chunk_index: int = 0
    embedding: list[float] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EventType(StrEnum):
    USER_MESSAGE = "user_message"
    SCHEDULED_WAKE = "scheduled_wake"
    MANUAL_WAKE = "manual_wake"
    TOOL_EXECUTION = "tool_execution"
    SYSTEM = "system"


class EventDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    event_id: str
    user_id: str | None = None
    event_type: EventType
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ToolLogDocument(AppBaseModel):
    id: str | None = Field(default=None, alias="_id")
    tool_name: str
    user_id: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
    response: dict[str, Any] = Field(default_factory=dict)
    duration_ms: float = 0.0
    success: bool = True
    timestamp: datetime = Field(default_factory=datetime.utcnow)
