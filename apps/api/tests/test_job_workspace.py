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


def _planned_job(client: TestClient) -> str:
    client.post(
        "/prompts/manual",
        json={
            "title": "Health API",
            "optimized_prompt": "Create GET /health returning status ok.",
            "prompt_id": "manual-health",
        },
    )
    job_id = client.post("/prompts/manual-health/jobs").json()["job"]["job_id"]
    planned = client.post(f"/jobs/{job_id}/plan")
    assert planned.status_code == 200
    return job_id


def test_workspace_files_snapshot_and_context(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = _planned_job(client)
    created = client.post(f"/jobs/{job_id}/workspace")
    assert created.status_code == 200
    assert created.json()["files"] == []
    written = client.post(
        f"/jobs/{job_id}/workspace/files",
        json={"path": "app/main.py", "content": "def health():\n    return {'status': 'ok'}\n"},
    )
    assert written.status_code == 200
    assert "app/main.py" in written.json()["files"]
    read = client.get(f"/jobs/{job_id}/workspace/files", params={"path": "app/main.py"})
    assert read.status_code == 200
    assert "health" in read.json()["content"]
    leaked = client.post(
        f"/jobs/{job_id}/workspace/files",
        json={"path": "../logs/escape.txt", "content": "nope"},
    )
    assert leaked.status_code == 400
    snap = client.post(f"/jobs/{job_id}/workspace/snapshots", json={"name": "before"})
    assert snap.status_code == 200
    assert snap.json()["snapshots"] == ["before"]
    context = client.get(f"/jobs/{job_id}/context")
    assert context.status_code == 200
    assert any(item["path"] == "app/main.py" for item in context.json()["files"])
    assert any(item["name"] == "health" for item in context.json()["symbols"])
    search = client.post(f"/jobs/{job_id}/context/search", json={"pattern": "status"})
    assert search.status_code == 200
    assert search.json()["hits"][0]["path"] == "app/main.py"


def test_workspace_before_plan_conflicts(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
    response = client.post(f"/jobs/{job_id}/workspace")
    assert response.status_code == 409
