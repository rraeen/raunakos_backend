from datetime import UTC, datetime
from typing import Any

from app.db.repositories.base import BaseRepository, new_id


class NotificationLogsRepository(BaseRepository):
    collection_name = "notification_logs"

    async def create_log(
        self,
        *,
        user_id: str,
        event_type: str,
        channel: str,
        status: str,
        error: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        truncated = payload or {}
        if len(str(truncated)) > 4000:
            truncated = {**truncated, "message": str(truncated.get("message", ""))[:500]}
        return await self.insert(
            {
                "notification_id": new_id(),
                "user_id": user_id,
                "event_type": event_type,
                "channel": channel,
                "status": status,
                "error": error,
                "payload": truncated,
                "sent_at": datetime.now(UTC),
            }
        )


notification_logs_repo = NotificationLogsRepository()


notification_logs_repo = NotificationLogsRepository()
