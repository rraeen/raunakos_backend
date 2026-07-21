from typing import Any

from fastapi.responses import JSONResponse

from app.models.common import ErrorBody, ErrorResponse, SuccessResponse


def success_response(data: Any = None, *, status_code: int = 200) -> dict[str, Any]:
    return SuccessResponse(success=True, data=data).model_dump()


def error_response(
    *,
    code: str,
    message: str,
    status_code: int = 400,
) -> JSONResponse:
    payload = ErrorResponse(
        success=False,
        error=ErrorBody(code=code, message=message),
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())
