from __future__ import annotations

from typing import Any

import httpx

from breach_domain import ComponentStatus, ModelRole
from breach_models import ChatMessage, ModelClientError, ModelRequest, ModelResponse


class OpenAICompatibleClient:
    """HTTP ModelClient for llama.cpp, vLLM, and other OpenAI-compatible servers."""

    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        role: ModelRole | None = None,
        api_key: str | None = None,
        client: httpx.AsyncClient | None = None,
        timeout: float = 2.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._role = role
        self._api_key = api_key
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def generate(self, request: ModelRequest) -> ModelResponse:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [_message_payload(message) for message in request.messages],
        }
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.temperature is not None:
            payload["temperature"] = request.temperature
        body = await self._post_json("/chat/completions", payload)
        return _response_from_completion(body, default_model=self._model, role=self._role)

    async def health(self) -> ComponentStatus:
        try:
            response = await self._request("GET", "/models")
        except ModelClientError:
            return ComponentStatus.UNREACHABLE
        if response.status_code == 200:
            return ComponentStatus.OK
        return ComponentStatus.UNREACHABLE

    async def _post_json(self, path: str, payload: dict[str, Any]) -> Any:
        response = await self._request("POST", path, json=payload)
        if response.is_error:
            raise ModelClientError(
                f"OpenAI-compatible {path} returned HTTP {response.status_code}"
            )
        try:
            return response.json()
        except ValueError as exc:
            raise ModelClientError(f"OpenAI-compatible {path} returned invalid JSON") from exc

    async def _request(
        self,
        method: str,
        path: str,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        url = f"{self._base_url}{path}"
        headers: dict[str, str] = {}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        try:
            return await self._client.request(method, url, json=json, headers=headers or None)
        except httpx.HTTPError as exc:
            raise ModelClientError(f"OpenAI-compatible request failed: {url}") from exc


def _message_payload(message: ChatMessage) -> dict[str, str]:
    return {"role": message.role, "content": message.content}


def _response_from_completion(
    body: Any, *, default_model: str, role: ModelRole | None
) -> ModelResponse:
    if not isinstance(body, dict):
        raise ModelClientError("OpenAI-compatible completion was not an object")
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ModelClientError("OpenAI-compatible completion missing choices")
    first = choices[0]
    if not isinstance(first, dict):
        raise ModelClientError("OpenAI-compatible choice was not an object")
    message = first.get("message") if isinstance(first.get("message"), dict) else {}
    text = message.get("content") if isinstance(message, dict) else None
    if not isinstance(text, str):
        raise ModelClientError("OpenAI-compatible completion missing message content")
    usage_raw = body.get("usage") if isinstance(body.get("usage"), dict) else {}
    usage: dict[str, int] = {}
    if isinstance(usage_raw, dict):
        for key, value in usage_raw.items():
            if isinstance(value, int):
                usage[str(key)] = value
    model = body.get("model")
    finish = first.get("finish_reason")
    return ModelResponse(
        text=text,
        model=str(model) if isinstance(model, str) and model else default_model,
        role=role,
        finish_reason=str(finish) if isinstance(finish, str) else None,
        usage=usage,
    )
