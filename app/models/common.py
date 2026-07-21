from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class AppBaseModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)


class SuccessResponse(AppBaseModel, Generic[T]):
    success: bool = True
    data: T | None = None


class ErrorBody(AppBaseModel):
    code: str
    message: str


class ErrorResponse(AppBaseModel):
    success: bool = False
    error: ErrorBody


class PaginatedData(AppBaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int = 1
    page_size: int = 20


class TimestampMixin(AppBaseModel):
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class HealthResponse(AppBaseModel):
    status: str
