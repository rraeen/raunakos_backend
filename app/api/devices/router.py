from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.auth.dependencies import get_current_user
from app.db.repositories.device_tokens import device_tokens_repo
from app.utils.responses import success_response

router = APIRouter(prefix="/devices", tags=["devices"])


class RegisterDeviceRequest(BaseModel):
    fcm_token: str = Field(min_length=1)
    platform: str = "android"
    device_id: str | None = None


@router.post("/register")
async def register_device(
    payload: RegisterDeviceRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    doc = await device_tokens_repo.upsert_token(
        user_id=str(user["_id"]),
        fcm_token=payload.fcm_token,
        platform=payload.platform,
        device_id=payload.device_id,
    )
    return success_response(
        {
            "token_id": doc.get("token_id"),
            "fcm_token": doc.get("fcm_token"),
            "platform": doc.get("platform"),
            "device_id": doc.get("device_id"),
            "enabled": doc.get("enabled", True),
        }
    )


@router.delete("/{token}")
async def unregister_device(token: str, user: dict = Depends(get_current_user)) -> dict:
    deleted = await device_tokens_repo.delete_token(
        user_id=str(user["_id"]),
        fcm_token=token,
    )
    return success_response({"deleted": deleted, "fcm_token": token})
