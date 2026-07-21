from typing import Any

from app.db.repositories.base import BaseRepository


class AgentStateRepository(BaseRepository):
    collection_name = "agent_state"

    async def get_for_user(self, user_id: str) -> dict[str, Any] | None:
        return await self.find_one({"user_id": user_id})

    async def upsert_for_user(self, user_id: str, data: dict[str, Any]) -> dict[str, Any]:
        existing = await self.get_for_user(user_id)
        if existing:
            updated = await self.update_one({"user_id": user_id}, data)
            return updated or existing
        payload = {"user_id": user_id, "execution_status": "idle", **data}
        return await self.insert(payload)


agent_state_repo = AgentStateRepository()
