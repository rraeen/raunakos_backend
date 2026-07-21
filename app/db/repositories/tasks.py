from datetime import UTC, datetime
from typing import Any

from pymongo import ReturnDocument

from app.db.client import get_collection
from app.db.repositories.base import BaseRepository, new_id, serialize_doc
from app.models.documents import TaskStatus


class TasksRepository(BaseRepository):
    collection_name = "tasks"

    async def create(
        self,
        *,
        user_id: str,
        task_type: str,
        wake_at: datetime,
        prompt: str = "",
        conversation_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        priority: int = 0,
    ) -> dict[str, Any]:
        if wake_at.tzinfo is None:
            wake_at = wake_at.replace(tzinfo=UTC)
        else:
            wake_at = wake_at.astimezone(UTC)
        return await self.insert(
            {
                "task_id": new_id(),
                "user_id": user_id,
                "task_type": task_type,
                "wake_at": wake_at,
                "status": TaskStatus.SCHEDULED.value,
                "priority": priority,
                "prompt": prompt,
                "conversation_id": conversation_id,
                "metadata": metadata or {},
                "retry_count": 0,
            }
        )

    async def get_by_task_id(self, task_id: str) -> dict[str, Any] | None:
        return await self.find_one({"task_id": task_id})

    async def list_for_user(self, user_id: str, *, limit: int = 50) -> list[dict[str, Any]]:
        return await self.find_many(
            {"user_id": user_id},
            sort=[("wake_at", 1)],
            limit=limit,
        )

    async def list_due(self, now: datetime, *, limit: int = 50) -> list[dict[str, Any]]:
        if now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        else:
            now = now.astimezone(UTC)
        return await self.find_many(
            {
                "status": {"$in": [TaskStatus.SCHEDULED.value, TaskStatus.WAITING.value]},
                "wake_at": {"$lte": now},
            },
            sort=[("priority", -1), ("wake_at", 1)],
            limit=limit,
        )

    async def list_pending(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return await self.find_many(
            {
                "status": {"$in": [TaskStatus.SCHEDULED.value, TaskStatus.WAITING.value]},
            },
            sort=[("wake_at", 1)],
            limit=limit,
        )

    async def update_status(
        self,
        task_id: str,
        status: TaskStatus | str,
        **extra: Any,
    ) -> dict[str, Any] | None:
        status_value = status.value if isinstance(status, TaskStatus) else status
        update = {"status": status_value, **extra}
        return await self.update_one({"task_id": task_id}, update)

    async def claim_due_task(self, task_id: str) -> dict[str, Any] | None:
        """Atomically move scheduled/waiting -> executing. Returns None if already claimed."""
        now = datetime.now(UTC)
        result = await get_collection(self.collection_name).find_one_and_update(
            {
                "task_id": task_id,
                "status": {"$in": [TaskStatus.SCHEDULED.value, TaskStatus.WAITING.value]},
            },
            {
                "$set": {
                    "status": TaskStatus.EXECUTING.value,
                    "updated_at": now,
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return serialize_doc(result)


tasks_repo = TasksRepository()
