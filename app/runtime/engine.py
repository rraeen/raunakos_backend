from typing import Any

from app.chat.service import chat_service
from app.config.settings import settings
from app.events.service import event_service
from app.llm.factory import get_llm_provider
from app.llm.models import LLMMessage, LLMRequest
from app.memory.service import memory_manager
from app.models.documents import EventType, MessageRole
from app.notifications.event_models import OutboundEventType
from app.notifications.service import notification_service
from app.planner.service import PlanActionType, planner
from app.runtime.context import RuntimeEvent, RuntimeResult, RuntimeState
from app.runtime.context_builder import context_builder
from app.scheduler.service import task_service
from app.tools.manager import tool_manager
from app.utils.logging import get_logger

logger = get_logger(__name__)


class AgentRuntime:
    def __init__(self) -> None:
        self.state = RuntimeState.IDLE

    async def handle_event(self, event: RuntimeEvent) -> RuntimeResult:
        self.state = RuntimeState.RECEIVE_EVENT
        await event_service.record(
            event_type=event.event_type,
            user_id=event.user_id,
            payload={
                "conversation_id": event.conversation_id,
                "message": event.message,
                "task_id": event.task_id,
                **event.payload,
            },
        )

        self.state = RuntimeState.BUILD_CONTEXT
        context = await context_builder.build(event)

        conversation_id = event.conversation_id
        if event.user_id and event.event_type == EventType.USER_MESSAGE:
            if not conversation_id:
                conversation = await chat_service.create_conversation(user_id=event.user_id)
                conversation_id = conversation["conversation_id"]
                event.conversation_id = conversation_id
                context.conversation = conversation
            if event.message:
                await chat_service.add_message(
                    conversation_id=conversation_id,
                    role=MessageRole.USER,
                    content=event.message,
                )

        self.state = RuntimeState.PLAN
        plan = planner.plan(context)

        self.state = RuntimeState.EXECUTE
        tool_results: list[dict[str, Any]] = []
        task_ids: list[str] = []

        for action in plan.actions:
            if action.action_type == PlanActionType.USE_TOOL and action.tool_name:
                params = dict(action.tool_params)
                params.setdefault("user_id", event.user_id)
                params.setdefault("conversation_id", conversation_id)
                if (
                    event.event_type == EventType.USER_MESSAGE
                    and event.message
                    and "raw_message" not in params
                ):
                    params["raw_message"] = event.message
                result = await tool_manager.execute(
                    action.tool_name,
                    params,
                    user_id=event.user_id,
                )
                tool_results.append(
                    {
                        "tool": action.tool_name,
                        "result": result.model_dump(),
                    }
                )
                if result.success and result.data.get("task_id"):
                    task_ids.append(result.data["task_id"])

        assistant_text = ""
        if any(a.action_type == PlanActionType.CALL_LLM for a in plan.actions):
            assistant_text = await self._call_llm(context, tool_results)
        elif tool_results:
            assistant_text = "Completed requested tool actions."
        else:
            assistant_text = "No action required."

        self.state = RuntimeState.UPDATE_STATE
        if conversation_id and assistant_text:
            await chat_service.add_message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=assistant_text,
            )
        if event.user_id and event.message and event.event_type == EventType.USER_MESSAGE:
            await memory_manager.promote_from_message(event.user_id, event.message)

        if event.task_id:
            await task_service.mark_completed(event.task_id)

        if event.user_id and assistant_text:
            outbound_type = (
                OutboundEventType.REMINDER
                if event.event_type == EventType.SCHEDULED_WAKE
                else OutboundEventType.ASSISTANT_MESSAGE
            )
            await notification_service.dispatch_outbound(
                user_id=event.user_id,
                message=assistant_text,
                conversation_id=conversation_id,
                event_type=outbound_type,
                speak=True,
            )

        self.state = RuntimeState.RESPOND
        result = RuntimeResult(
            response=assistant_text,
            conversation_id=conversation_id,
            actions=[
                {"type": a.action_type.value, "tool_name": a.tool_name} for a in plan.actions
            ],
            task_ids=task_ids,
            metadata={"tool_results": tool_results, "plan_notes": plan.notes},
        )

        self.state = RuntimeState.SLEEP
        self.state = RuntimeState.IDLE
        return result

    async def _call_llm(self, context, tool_results: list[dict[str, Any]]) -> str:
        system_parts = [
            "You are an AI assistant running inside an Agent Runtime.",
            "Be concise and helpful.",
            f"Current time (UTC): {context.now.isoformat()}",
        ]
        if context.event.event_type == EventType.SCHEDULED_WAKE:
            system_parts.append(
                "This is a scheduled reminder delivery. "
                "Notify the user clearly about the reminder. "
                "Do not create another reminder unless the user explicitly asks."
            )
        if context.memories:
            memory_lines = "\n".join(f"- {m.get('content')}" for m in context.memories[:10])
            system_parts.append(f"Known memories:\n{memory_lines}")
        if context.knowledge:
            knowledge_lines = "\n".join(f"- {k.get('content')}" for k in context.knowledge[:3])
            system_parts.append(f"Retrieved knowledge:\n{knowledge_lines}")
        if tool_results:
            system_parts.append(f"Tool results: {tool_results}")

        messages = [LLMMessage(role="system", content="\n\n".join(system_parts))]
        for msg in context.messages[-20:]:
            role = msg.get("role", "user")
            if role not in {"user", "assistant", "system"}:
                role = "user"
            messages.append(LLMMessage(role=role, content=msg.get("content", "")))

        if context.event.message and not any(
            m.content == context.event.message for m in messages if m.role == "user"
        ):
            messages.append(LLMMessage(role="user", content=context.event.message))

        provider = get_llm_provider()
        response = await provider.generate(LLMRequest(messages=messages))
        return response.content

    def status(self) -> dict[str, Any]:
        return {"state": self.state.value}


agent_runtime = AgentRuntime()


async def handle_task_wakeup(task_id: str) -> None:
    """Assumes the task was already atomically claimed (status=executing)."""
    from app.db.repositories.tasks import tasks_repo

    task = await tasks_repo.get_by_task_id(task_id)
    if not task:
        logger.warning("wakeup_missing_task", task_id=task_id)
        return

    prompt = task.get("prompt") or f"Execute scheduled task {task.get('task_type')}"
    delivery = (task.get("metadata") or {}).get("delivery_text") or prompt
    message = f"Deliver this reminder to the user now: {delivery}"

    try:
        event = RuntimeEvent(
            event_type=EventType.SCHEDULED_WAKE,
            user_id=task["user_id"],
            conversation_id=task.get("conversation_id"),
            task_id=task_id,
            message=message,
            payload={"task": task},
        )
        await agent_runtime.handle_event(event)
    except Exception as exc:
        logger.exception("task_wakeup_failed", task_id=task_id, error=str(exc))
        retry_count = int(task.get("retry_count") or 0) + 1
        max_retries = settings.task_max_retries
        if retry_count <= max_retries:
            await task_service.schedule_retry(
                task_id,
                retry_count=retry_count,
                delay_seconds=60 * retry_count,
            )
            logger.info(
                "task_retry_scheduled",
                task_id=task_id,
                retry_count=retry_count,
                max_retries=max_retries,
            )
        else:
            await task_service.mark_failed(task_id, error=str(exc))
            logger.error("task_permanently_failed", task_id=task_id, retries=retry_count)
