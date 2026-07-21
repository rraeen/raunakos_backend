from typing import Any

from app.db.repositories.base import BaseRepository, new_id


class DeviceTokensRepository(BaseRepository):
    collection_name = "device_tokens"

    async def upsert_token(
        self,
        *,
        user_id: str,
        fcm_token: str,
        platform: str = "android",
        device_id: str | None = None,
    ) -> dict[str, Any]:
        existing = await self.find_one({"user_id": user_id, "fcm_token": fcm_token})
        if existing:
            updated = await self.update_one(
                {"user_id": user_id, "fcm_token": fcm_token},
                {"platform": platform, "device_id": device_id, "enabled": True},
            )
            return updated or existing
        return await self.insert(
            {
                "token_id": new_id(),
                "user_id": user_id,
                "fcm_token": fcm_token,
                "platform": platform,
                "device_id": device_id,
                "enabled": True,
            }
        )

    async def list_for_user(self, user_id: str) -> list[dict[str, Any]]:
        return await self.find_many(
            {"user_id": user_id, "enabled": True},
            limit=50,
        )

    async def delete_token(self, *, user_id: str, fcm_token: str) -> bool:
        return await self.delete_one({"user_id": user_id, "fcm_token": fcm_token})

    async def disable_token(self, fcm_token: str) -> None:
        await self.update_one({"fcm_token": fcm_token}, {"enabled": False}, set_updated_at=True)


device_tokens_repo = DeviceTokensRepository()
