from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import RuntimeProfile
from breach_prompts import ManualPromptSource
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)
from breach_workspace import WorkspaceService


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
        workspace_service=WorkspaceService(tmp_path / "jobs"),
    )
    return TestClient(app)


def test_orchestrate_golden_path(tmp_path: Path) -> None:
    client = _client(tmp_path)
    client.post(
        "/prompts/manual",
        json={
            "title": "Health API",
            "optimized_prompt": "Create GET /health returning status ok.",
            "prompt_id": "manual-health",
        },
    )
    job_id = client.post("/prompts/manual-health/jobs").json()["job"]["job_id"]
    assert client.post(f"/jobs/{job_id}/plan").status_code == 200
    ran = client.post(f"/jobs/{job_id}/orchestrate")
    assert ran.status_code == 200
    payload = ran.json()
    assert payload["status"] == "COMPLETED"
    assert set(payload["ready_task_ids"]) == set()
    statuses = {item["task_id"]: item["status"] for item in payload["tasks"]}
    assert statuses == {"scaffold": "COMPLETED", "tests": "COMPLETED", "docs": "COMPLETED"}
    stored = client.get(f"/jobs/{job_id}/orchestration")
    assert stored.status_code == 200
    assert stored.json()["status"] == "COMPLETED"
    files = client.get(f"/jobs/{job_id}/workspace").json()["files"]
    assert "app/main.py" in files
    assert "tests/test_health.py" in files
    assert "README.md" in files
    agents = client.get(f"/jobs/{job_id}/agents")
    assert agents.status_code == 200
    assert len(agents.json()) == 3



def test_orchestrate_before_plan_conflicts(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
    response = client.post(f"/jobs/{job_id}/orchestrate")
    assert response.status_code == 409
