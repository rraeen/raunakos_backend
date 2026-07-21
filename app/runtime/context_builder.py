from app.db.repositories.conversations import conversations_repo
from app.db.repositories.messages import messages_repo
from app.db.repositories.tasks import tasks_repo
from app.db.repositories.users import users_repo
from app.memory.service import memory_manager
from app.runtime.context import RuntimeContext, RuntimeEvent
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ContextBuilder:
    async def build(self, event: RuntimeEvent) -> RuntimeContext:
        user = None
        if event.user_id:
            user = await users_repo.get_by_id(event.user_id)

        conversation = None
        messages: list[dict] = []
        if event.conversation_id:
            conversation = await conversations_repo.get_by_conversation_id(event.conversation_id)
            if conversation:
                messages = await messages_repo.list_for_conversation(event.conversation_id)

        memories: list[dict] = []
        pending_tasks: list[dict] = []
        if event.user_id:
            memories = await memory_manager.list_memories(event.user_id, limit=20)
            pending_tasks = await tasks_repo.list_for_user(event.user_id, limit=20)

        available_tools: list[str] = []
        try:
            from app.tools.registry import tool_registry

            available_tools = tool_registry.list_names()
        except Exception:
            available_tools = []

        knowledge: list[dict] = []
        if event.user_id and event.message:
            try:
                from app.rag.service import rag_service

                knowledge = await rag_service.search(event.user_id, event.message, top_k=3)
            except Exception:
                knowledge = []

        logger.info(
            "context_built",
            user_id=event.user_id,
            conversation_id=event.conversation_id,
            message_count=len(messages),
            memory_count=len(memories),
        )

        return RuntimeContext(
            event=event,
            user=user,
            conversation=conversation,
            messages=messages,
            memories=memories,
            pending_tasks=pending_tasks,
            knowledge=knowledge,
            available_tools=available_tools,
        )


context_builder = ContextBuilder()
