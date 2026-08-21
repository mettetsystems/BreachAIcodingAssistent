from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import PlanningMode, RuntimeProfile
from breach_hardware import MockContainerRuntime, MockHardwareProvider
from breach_planning import HybridPlanningRouter, MockPlanningRouter, golden_health_plan
from breach_prompts import ManualPromptSource
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)
from breach_switchyard import SwitchyardClient


def _handler(route: str):
    def inner(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        if path == "/v1/classify":
            return httpx.Response(200, json={"route": route, "reason": "mock"})
        if path == "/v1/plan":
            return httpx.Response(
                200,
                json={"plan": golden_health_plan().model_dump(mode="json")},
            )
        return httpx.Response(404)

    return inner


def _app(tmp_path: Path, *, classify: str, local_only: bool) -> TestClient:
    store = ManualPromptSource()
    http = httpx.AsyncClient(transport=httpx.MockTransport(_handler(classify)), timeout=1.0)
    switchyard = SwitchyardClient("http://switchyard.test", client=http)
    router = HybridPlanningRouter(
        switchyard,
        MockPlanningRouter(),
        switchyard,
        local_only=local_only,
    )
    app = create_app(
        config=AppConfig(
            profile=RuntimeProfile.CPU,
            local_only=local_only,
            planning_mode=PlanningMode.HYBRID,
            switchyard_base_url="http://switchyard.test",
            models={},
            gpu_role_mapping={},
        ),
        path_provider=MockPathProvider(tmp_path / "Documents"),
        job_service=JobService(
            MemoryJobRepository(),
            MemoryEventRepository(),
            MemoryStorageHealth(),
        ),
        prompt_source=store,
        prompt_store=store,
        planning_router=router,
        switchyard_client=switchyard,
        hardware_provider=MockHardwareProvider(),
        container_runtime=MockContainerRuntime(available=False),
    )
    return TestClient(app)


def _imported_job(client: TestClient) -> str:
    client.post(
        "/prompts/manual",
        json={
            "title": "Health API",
            "optimized_prompt": "Create GET /health returning status ok.",
            "prompt_id": "manual-health",
        },
    )
    return client.post("/prompts/manual-health/jobs").json()["job"]["job_id"]


def test_switchyard_mock_local_route_plans(tmp_path: Path) -> None:
    client = _app(tmp_path, classify="local", local_only=True)
    assert client.get("/health/system").json()["switchyard"] == "ok"
    job_id = _imported_job(client)
    planned = client.post(f"/jobs/{job_id}/plan")
    assert planned.status_code == 200
    assert planned.json()["status"] == "PLAN_CREATED"
    assert planned.json()["plan"]["tasks"][0]["task_id"] == "scaffold"


def test_switchyard_mock_foundation_denied_when_local_only(tmp_path: Path) -> None:
    client = _app(tmp_path, classify="foundation", local_only=True)
    job_id = _imported_job(client)
    planned = client.post(f"/jobs/{job_id}/plan")
    assert planned.status_code == 409
