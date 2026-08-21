import httpx
import pytest

from breach_domain import ComponentStatus, ModelRole
from breach_models import ChatMessage, ModelClientError, ModelRequest
from breach_openai_compatible import OpenAICompatibleClient

COMPLETION = {
    "id": "chatcmpl-1",
    "model": "qwen-coder",
    "choices": [
        {
            "index": 0,
            "message": {
                "role": "assistant",
                "content": "def health():\n    return {'status': 'ok'}\n",
            },
            "finish_reason": "stop",
        }
    ],
    "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20},
}


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/models") and request.method == "GET":
        return httpx.Response(200, json={"data": [{"id": "qwen-coder"}]})
    if path.endswith("/chat/completions") and request.method == "POST":
        return httpx.Response(200, json=COMPLETION)
    return httpx.Response(404)


@pytest.mark.asyncio
async def test_openai_compatible_generate_and_health() -> None:
    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler), timeout=1.0) as client:
        model = OpenAICompatibleClient(
            "http://127.0.0.1:8000/v1",
            "qwen-coder",
            role=ModelRole.CODER,
            client=client,
        )
        assert await model.health() is ComponentStatus.OK
        response = await model.generate(
            ModelRequest(messages=[ChatMessage(role="user", content="write GET /health")])
        )
        assert "status" in response.text
        assert response.model == "qwen-coder"
        assert response.role is ModelRole.CODER
        assert response.usage["total_tokens"] == 20


@pytest.mark.asyncio
async def test_openai_compatible_health_unreachable() -> None:
    def boom(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="down")

    async with httpx.AsyncClient(transport=httpx.MockTransport(boom), timeout=1.0) as client:
        model = OpenAICompatibleClient("http://127.0.0.1:8000/v1", "qwen-coder", client=client)
        assert await model.health() is ComponentStatus.UNREACHABLE


@pytest.mark.asyncio
async def test_openai_compatible_generate_error() -> None:
    def boom(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    async with httpx.AsyncClient(transport=httpx.MockTransport(boom), timeout=1.0) as client:
        model = OpenAICompatibleClient("http://127.0.0.1:8000/v1", "qwen-coder", client=client)
        with pytest.raises(ModelClientError):
            await model.generate(
                ModelRequest(messages=[ChatMessage(role="user", content="write GET /health")])
            )
