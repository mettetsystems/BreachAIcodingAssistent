import httpx
import pytest

from breach_promptpiper import PromptPiperSource
from breach_prompts import PromptKind, PromptNotFoundError, PromptSourceError
from breach_prompts.spec import CodingPromptSpec, CoreTaskScope, TechnicalContext

PROMPT_ID = "health-api-abcd1234"
SPEC = CodingPromptSpec(
    technical_context=TechnicalContext(environment="Python 3.12 with FastAPI"),
    core_task_scope=CoreTaskScope(
        task_type="feature",
        objective="Add GET /health for a local FastAPI service",
    ),
).model_dump_json()


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/registry/prompts":
        return httpx.Response(
            200,
            json=[
                {
                    "prompt_id": PROMPT_ID,
                    "version": 1,
                    "title": "Health API",
                    "abstract": "health endpoint",
                    "tags": ["api"],
                }
            ],
        )
    if path == f"/registry/prompts/{PROMPT_ID}":
        return httpx.Response(
            200,
            json={
                "metadata": {
                    "prompt_id": PROMPT_ID,
                    "title": "Health API",
                    "version": 1,
                    "abstract": "health endpoint",
                    "tags": ["api"],
                },
                "canonical_prompt": "fallback markdown",
            },
        )
    if path == f"/registry/prompts/{PROMPT_ID}/artifacts/coding_prompt_spec.json":
        return httpx.Response(200, text=SPEC)
    if path == f"/registry/prompts/{PROMPT_ID}/artifacts/optimized_prompt.md":
        return httpx.Response(200, text="# Optimized health API\n")
    return httpx.Response(404)


@pytest.fixture
async def source() -> PromptPiperSource:
    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler), timeout=1.0) as client:
        yield PromptPiperSource("http://promptpiper.test", client=client)


@pytest.mark.asyncio
async def test_promptpiper_http_list_and_get(source: PromptPiperSource) -> None:
    listed = await source.list_prompts()
    assert listed[0].prompt_id == PROMPT_ID
    assert listed[0].source is PromptKind.PROMPTPIPER
    loaded = await source.get_prompt(PROMPT_ID)
    assert loaded.spec.objective.startswith("Add GET /health")
    assert loaded.optimized_prompt.startswith("# Optimized")


@pytest.mark.asyncio
async def test_promptpiper_http_not_found() -> None:
    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler), timeout=1.0) as client:
        piper = PromptPiperSource("http://promptpiper.test", client=client)
        with pytest.raises(PromptNotFoundError):
            await piper.get_prompt("missing")


@pytest.mark.asyncio
async def test_promptpiper_http_error() -> None:
    def boom(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="down")

    async with httpx.AsyncClient(transport=httpx.MockTransport(boom), timeout=1.0) as client:
        piper = PromptPiperSource("http://promptpiper.test", client=client)
        with pytest.raises(PromptSourceError):
            await piper.list_prompts()
