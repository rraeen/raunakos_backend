from typing import Any

from app.db.repositories.base import BaseRepository, new_id
from app.models.documents import EventType


class EventsRepository(BaseRepository):
    collection_name = "events"

    async def create(
        self,
        *,
        event_type: EventType | str,
        payload: dict[str, Any] | None = None,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        type_value = event_type.value if isinstance(event_type, EventType) else event_type
        return await self.insert(
            {
                "event_id": new_id(),
                "user_id": user_id,
                "event_type": type_value,
                "payload": payload or {},
            }
        )


events_repo = EventsRepository()
