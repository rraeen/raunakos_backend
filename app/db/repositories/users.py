from typing import Any

from bson import ObjectId

from app.db.repositories.base import BaseRepository


class UsersRepository(BaseRepository):
    collection_name = "users"

    async def create_user(
        self,
        *,
        email: str,
        name: str,
        password_hash: str,
        timezone: str = "UTC",
    ) -> dict[str, Any]:
        return await self.insert(
            {
                "email": email.lower().strip(),
                "name": name,
                "password_hash": password_hash,
                "preferences": {"language": "en", "timezone": timezone},
                "timezone": timezone,
            }
        )

    async def get_by_email(self, email: str) -> dict[str, Any] | None:
        return await self.find_one({"email": email.lower().strip()})

    async def get_by_id(self, user_id: str) -> dict[str, Any] | None:
        if ObjectId.is_valid(user_id):
            doc = await self.find_one({"_id": ObjectId(user_id)})
            if doc:
                return doc
        return await self.find_one({"_id": user_id})

    async def update_by_id(self, user_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        if ObjectId.is_valid(user_id):
            return await self.update_one({"_id": ObjectId(user_id)}, updates)
        return await self.update_one({"_id": user_id}, updates)


users_repo = UsersRepository()
