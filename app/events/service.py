from app.db.repositories.events import events_repo
from app.models.documents import EventType


class EventService:
    async def record(
        self,
        *,
        event_type: EventType | str,
        user_id: str | None = None,
        payload: dict | None = None,
    ) -> dict:
        return await events_repo.create(
            event_type=event_type,
            user_id=user_id,
            payload=payload or {},
        )


event_service = EventService()
