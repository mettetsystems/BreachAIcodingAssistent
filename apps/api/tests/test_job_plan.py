from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import JobStatus, RuntimeProfile
from breach_prompts import ManualPromptSource
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


def _client(tmp_path: Path) -> TestClient:
    store = ManualPromptSource()
    config = AppConfig(
        profile=RuntimeProfile.CPU,
        local_only=True,
        models={},
        gpu_role_mapping={},
    )
    app = create_app(
        config=config,
        path_provider=MockPathProvider(tmp_path / "Documents"),
        job_service=JobService(
            MemoryJobRepository(),
            MemoryEventRepository(),
            MemoryStorageHealth(),
        ),
        prompt_source=store,
        prompt_store=store,
    )
    return TestClient(app)


def test_plan_after_prompt_import(tmp_path: Path) -> None:
    client = _client(tmp_path)
    client.post(
        "/prompts/manual",
        json={
            "title": "Health API",
            "optimized_prompt": "Create GET /health returning status ok.",
            "prompt_id": "manual-health",
        },
    )
    started = client.post("/prompts/manual-health/jobs")
    assert started.status_code == 200
    job_id = started.json()["job"]["job_id"]
    planned = client.post(f"/jobs/{job_id}/plan")
    assert planned.status_code == 200
    payload = planned.json()
    assert payload["status"] == JobStatus.PLAN_CREATED.value
    assert payload["plan"]["tasks"][0]["task_id"] == "scaffold"


def test_plan_without_prompt_conflicts(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
    response = client.post(f"/jobs/{job_id}/plan")
    assert response.status_code == 409
