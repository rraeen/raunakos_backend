import json
from collections.abc import AsyncIterator

import httpx

from app.config.settings import settings
from app.llm.models import LLMRequest, LLMResponse
from app.utils.exceptions import AppError
from app.utils.logging import get_logger

logger = get_logger(__name__)

CN_BASE = "https://api.moonshot.cn/v1"
AI_BASE = "https://api.moonshot.ai/v1"


class KimiProvider:
    def __init__(self) -> None:
        self.api_key = settings.kimi_api_key.strip()
        self.base_url = settings.kimi_base_url.rstrip("/")
        self.model = settings.kimi_model

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise AppError(
                "KIMI_API_KEY is not configured",
                code="LLM_CONFIG_ERROR",
                status_code=500,
            )
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _alternate_base(self, base_url: str) -> str | None:
        normalized = base_url.rstrip("/")
        if normalized == CN_BASE:
            return AI_BASE
        if normalized == AI_BASE:
            return CN_BASE
        if "moonshot.cn" in normalized:
            return AI_BASE
        if "moonshot.ai" in normalized:
            return CN_BASE
        return None

    async def _post_chat(
        self,
        base_url: str,
        payload: dict,
        *,
        timeout: float = 60.0,
    ) -> httpx.Response:
        async with httpx.AsyncClient(timeout=timeout) as client:
            return await client.post(
                f"{base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
            )

    def _raise_provider_error(self, response: httpx.Response) -> None:
        body = response.text
        logger.error("kimi_error", status=response.status_code, body=body, base=self.base_url)
        hint = ""
        if response.status_code == 401:
            hint = (
                " Invalid API key or wrong region. "
                "Keys from platform.kimi.ai need KIMI_BASE_URL=https://api.moonshot.ai/v1; "
                "keys from platform.moonshot.cn need https://api.moonshot.cn/v1."
            )
        raise AppError(
            f"Kimi API error: {response.status_code}.{hint} Details: {body[:300]}",
            code="LLM_PROVIDER_ERROR",
            status_code=502,
        )

    def _payload(self, request: LLMRequest, *, stream: bool = False) -> dict:
        # kimi-k2 / kimi-k2.5 only allow temperature=1
        temperature = 1.0 if self.model.lower().startswith("kimi-k2") else request.temperature
        payload = {
            "model": self.model,
            "messages": [m.model_dump() for m in request.messages],
            "temperature": temperature,
            "max_tokens": request.max_tokens,
        }
        if stream:
            payload["stream"] = True
        return payload

    async def generate(self, request: LLMRequest) -> LLMResponse:
        payload = self._payload(request)

        response = await self._post_chat(self.base_url, payload)
        if response.status_code == 401:
            alternate = self._alternate_base(self.base_url)
            if alternate:
                logger.warning(
                    "kimi_401_retry_alternate",
                    from_base=self.base_url,
                    to_base=alternate,
                )
                retry = await self._post_chat(alternate, payload)
                if retry.status_code < 400:
                    self.base_url = alternate
                    data = retry.json()
                    content = data["choices"][0]["message"]["content"]
                    return LLMResponse(content=content, model=self.model, raw=data)
                response = retry

        if response.status_code >= 400:
            self._raise_provider_error(response)

        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return LLMResponse(content=content, model=self.model, raw=data)

    async def generate_stream(self, request: LLMRequest) -> AsyncIterator[str]:
        payload = self._payload(request, stream=True)
        bases = [self.base_url]
        alternate = self._alternate_base(self.base_url)
        if alternate:
            bases.append(alternate)

        last_error: str | None = None
        for base in bases:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{base}/chat/completions",
                    headers=self._headers(),
                    json=payload,
                ) as response:
                    if response.status_code == 401:
                        last_error = (await response.aread()).decode()
                        continue
                    if response.status_code >= 400:
                        body = await response.aread()
                        raise AppError(
                            f"Kimi stream error: {response.status_code} {body.decode()[:300]}",
                            code="LLM_PROVIDER_ERROR",
                            status_code=502,
                        )
                    self.base_url = base
                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data: "):
                            continue
                        data = line[6:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk["choices"][0].get("delta", {})
                            token = delta.get("content")
                            if token:
                                yield token
                        except Exception:
                            continue
                    return

        raise AppError(
            "Kimi stream auth failed on both .cn and .ai endpoints. "
            f"Check KIMI_API_KEY. Details: {(last_error or '')[:300]}",
            code="LLM_PROVIDER_ERROR",
            status_code=502,
        )
