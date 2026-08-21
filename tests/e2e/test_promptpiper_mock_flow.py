from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import RuntimeProfile
from breach_hardware import MockContainerRuntime, MockHardwareProvider
from breach_promptpiper import PromptPiperSource
from breach_prompts import ManualPromptSource, PromptKind
from breach_prompts.spec import CodingPromptSpec, CoreTaskScope, TechnicalContext
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)

PROMPT_ID = "health-api-e2e"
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
                }
            },
        )
    if path == f"/registry/prompts/{PROMPT_ID}/artifacts/coding_prompt_spec.json":
        return httpx.Response(200, text=SPEC)
    if path == f"/registry/prompts/{PROMPT_ID}/artifacts/optimized_prompt.md":
        return httpx.Response(200, text="# Optimized health API\nGET /health returns ok.\n")
    return httpx.Response(404)


def test_promptpiper_mock_lists_and_starts_job(tmp_path: Path) -> None:
    transport = httpx.MockTransport(_handler)
    http = httpx.AsyncClient(transport=transport, timeout=1.0)
    piper = PromptPiperSource("http://promptpiper.test", client=http)
    store = ManualPromptSource()
    app = create_app(
        config=AppConfig(
            profile=RuntimeProfile.CPU,
            local_only=True,
            models={},
            gpu_role_mapping={},
            promptpiper_base_url="http://promptpiper.test",
        ),
        path_provider=MockPathProvider(tmp_path / "Documents"),
        job_service=JobService(
            MemoryJobRepository(),
            MemoryEventRepository(),
            MemoryStorageHealth(),
        ),
        prompt_source=piper,
        prompt_store=store,
        hardware_provider=MockHardwareProvider(),
        container_runtime=MockContainerRuntime(available=False),
    )
    client = TestClient(app)
    listed = client.get("/prompts")
    assert listed.status_code == 200
    assert listed.json()[0]["prompt_id"] == PROMPT_ID
    assert listed.json()[0]["source"] == PromptKind.PROMPTPIPER.value
    started = client.post(f"/prompts/{PROMPT_ID}/jobs")
    assert started.status_code == 200
    assert started.json()["job"]["status"] == "PROMPT_IMPORTED"
    assert started.json()["prompt"]["source"] == PromptKind.PROMPTPIPER.value
    attached = client.get(f"/jobs/{started.json()['job']['job_id']}/prompt")
    assert "GET /health" in attached.json()["optimized_prompt"]
