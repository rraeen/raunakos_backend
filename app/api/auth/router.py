from fastapi import APIRouter, Depends

from app.auth.dependencies import get_current_user
from app.auth.models import AuthTokenResponse, LoginRequest, RegisterRequest, UserPublic
from app.auth.service import auth_service
from app.utils.responses import success_response

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register")
async def register(payload: RegisterRequest) -> dict:
    result: AuthTokenResponse = await auth_service.register(payload)
    return success_response(result.model_dump())


@router.post("/login")
async def login(payload: LoginRequest) -> dict:
    result: AuthTokenResponse = await auth_service.login(payload)
    return success_response(result.model_dump())


@router.get("/me")
async def me(user: dict = Depends(get_current_user)) -> dict:
    public = UserPublic(
        id=str(user["_id"]),
        email=user["email"],
        name=user["name"],
        timezone=user.get("timezone", "UTC"),
    )
    return success_response(public.model_dump())
