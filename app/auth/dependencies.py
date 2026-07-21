from typing import Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.jwt import decode_access_token
from app.auth.service import auth_service
from app.utils.exceptions import UnauthorizedError

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict[str, Any]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing bearer token", code="MISSING_TOKEN")

    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Invalid token payload", code="INVALID_TOKEN")

    return await auth_service.get_user_by_id(str(user_id))


async def get_current_user_id(user: dict[str, Any] = Depends(get_current_user)) -> str:
    return str(user["_id"])
