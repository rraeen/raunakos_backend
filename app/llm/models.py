from collections.abc import AsyncIterator
from typing import Any, Protocol

from pydantic import BaseModel, Field


class LLMMessage(BaseModel):
    role: str
    content: str


class LLMRequest(BaseModel):
    messages: list[LLMMessage]
    temperature: float = 1.0
    max_tokens: int = 1024


class LLMResponse(BaseModel):
    content: str
    model: str = ""
    raw: dict[str, Any] = Field(default_factory=dict)


class BaseLLMProvider(Protocol):
    async def generate(self, request: LLMRequest) -> LLMResponse: ...

    async def generate_stream(self, request: LLMRequest) -> AsyncIterator[str]: ...
