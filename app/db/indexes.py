from app.db.client import get_database
from app.utils.logging import get_logger

logger = get_logger(__name__)


async def ensure_indexes() -> None:
    db = get_database()

    await db.users.create_index("email", unique=True)
    await db.conversations.create_index("user_id")
    await db.conversations.create_index("conversation_id", unique=True)
    await db.messages.create_index("conversation_id")
    await db.messages.create_index([("conversation_id", 1), ("timestamp", 1)])
    await db.tasks.create_index("wake_at")
    await db.tasks.create_index("status")
    await db.tasks.create_index("user_id")
    await db.tasks.create_index("task_id", unique=True)
    await db.tasks.create_index([("status", 1), ("wake_at", 1)])
    await db.memories.create_index("user_id")
    await db.memories.create_index("memory_id", unique=True)
    await db.memories.create_index([("user_id", 1), ("type", 1)])
    await db.knowledge.create_index("user_id")
    await db.knowledge.create_index("knowledge_id", unique=True)
    await db.events.create_index("timestamp")
    await db.events.create_index("user_id")
    await db.tool_logs.create_index("timestamp")
    await db.agent_state.create_index("user_id", unique=True)
    await db.device_tokens.create_index([("user_id", 1), ("fcm_token", 1)], unique=True)
    await db.device_tokens.create_index("user_id")
    await db.notification_logs.create_index("user_id")
    await db.notification_logs.create_index("sent_at")
    await db.notification_logs.create_index("notification_id", unique=True)

    logger.info("mongodb_indexes_ensured")
