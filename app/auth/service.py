from typing import Any

from app.auth.jwt import create_access_token, hash_password, verify_password
from app.auth.models import AuthTokenResponse, LoginRequest, RegisterRequest, UserPublic
from app.db.repositories.users import users_repo
from app.utils.exceptions import ConflictError, UnauthorizedError


def _to_public(user: dict[str, Any]) -> UserPublic:
    return UserPublic(
        id=str(user["_id"]),
        email=user["email"],
        name=user["name"],
        timezone=user.get("timezone", "UTC"),
    )


class AuthService:
    async def register(self, payload: RegisterRequest) -> AuthTokenResponse:
        existing = await users_repo.get_by_email(payload.email)
        if existing:
            raise ConflictError("Email already registered", code="EMAIL_EXISTS")

        user = await users_repo.create_user(
            email=payload.email,
            name=payload.name,
            password_hash=hash_password(payload.password),
        )
        token = create_access_token(str(user["_id"]), extra={"email": user["email"]})
        return AuthTokenResponse(access_token=token, user=_to_public(user))

    async def login(self, payload: LoginRequest) -> AuthTokenResponse:
        user = await users_repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user["password_hash"]):
            raise UnauthorizedError("Invalid email or password", code="INVALID_CREDENTIALS")

        token = create_access_token(str(user["_id"]), extra={"email": user["email"]})
        return AuthTokenResponse(access_token=token, user=_to_public(user))

    async def get_user_by_id(self, user_id: str) -> dict[str, Any]:
        user = await users_repo.get_by_id(user_id)
        if not user:
            raise UnauthorizedError("User not found", code="USER_NOT_FOUND")
        return user


auth_service = AuthService()
