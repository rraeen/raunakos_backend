from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.db.repositories.users import users_repo
from app.utils.responses import success_response

router = APIRouter(prefix="/users", tags=["users"])


class UpdateProfileRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    timezone: str | None = None


@router.get("/profile")
async def get_profile(user: dict = Depends(get_current_user)) -> dict:
    return success_response(
        {
            "id": str(user["_id"]),
            "email": user["email"],
            "name": user["name"],
            "timezone": user.get("timezone", "UTC"),
            "preferences": user.get("preferences", {}),
        }
    )


@router.patch("/profile")
async def update_profile(
    payload: UpdateProfileRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    updates = payload.model_dump(exclude_none=True)
    updated = await users_repo.update_by_id(str(user["_id"]), updates)
    source = updated or user
    return success_response(
        {
            "id": str(source["_id"]),
            "email": source["email"],
            "name": source["name"],
            "timezone": source.get("timezone", "UTC"),
        }
    )
