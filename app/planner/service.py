from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from app.models.documents import EventType
from app.runtime.context import RuntimeContext


class PlanActionType(StrEnum):
    RESPOND_DIRECT = "respond_direct"
    USE_TOOL = "use_tool"
    CALL_LLM = "call_llm"
    CREATE_TASK = "create_task"
    USE_RAG = "use_rag"


class PlanAction(BaseModel):
    action_type: PlanActionType
    tool_name: str | None = None
    tool_params: dict[str, Any] = Field(default_factory=dict)
    reason: str = ""


class Plan(BaseModel):
    actions: list[PlanAction] = Field(default_factory=list)
    notes: str = ""


class Planner:
    def plan(self, context: RuntimeContext) -> Plan:
        event = context.event
        message = (event.message or "").lower()

        # Scheduled wakeups must deliver, never re-parse as a new reminder request.
        if event.event_type == EventType.SCHEDULED_WAKE:
            return Plan(
                actions=[
                    PlanAction(
                        action_type=PlanActionType.CALL_LLM,
                        reason="Deliver scheduled reminder/task to the user",
                    )
                ],
                notes="scheduled_wake_delivery",
            )

        actions: list[PlanAction] = []

        if any(word in message for word in ("remind", "reminder", "after", "in ")):
            actions.append(
                PlanAction(
                    action_type=PlanActionType.USE_TOOL,
                    tool_name="reminder",
                    tool_params={"raw_message": event.message or ""},
                    reason="User appears to request a reminder",
                )
            )

        if context.knowledge or "search" in message or "document" in message:
            actions.append(
                PlanAction(
                    action_type=PlanActionType.USE_RAG,
                    reason="Knowledge retrieval may help",
                )
            )

        actions.append(
            PlanAction(
                action_type=PlanActionType.CALL_LLM,
                reason="Generate assistant response",
            )
        )

        return Plan(actions=actions, notes="rule_based_v1")


planner = Planner()
