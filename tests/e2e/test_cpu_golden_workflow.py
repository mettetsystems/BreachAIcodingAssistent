from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import RuntimeProfile
from breach_hardware import MockContainerRuntime, MockHardwareProvider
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
        hardware_provider=MockHardwareProvider(),
        container_runtime=MockContainerRuntime(available=False),
    )
    return TestClient(app)


def test_cpu_mock_golden_path_health_api(tmp_path: Path) -> None:
    client = _client(tmp_path)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["profile"] == "cpu"

    created = client.post(
        "/prompts/manual",
        json={
            "title": "Health API",
            "optimized_prompt": "Create FastAPI GET /health returning status ok.",
            "prompt_id": "manual-health",
        },
    )
    assert created.status_code == 200
    started = client.post("/prompts/manual-health/jobs")
    assert started.status_code == 200
    job_id = started.json()["job"]["job_id"]
    assert started.json()["job"]["status"] == "PROMPT_IMPORTED"

    planned = client.post(f"/jobs/{job_id}/plan")
    assert planned.status_code == 200
    assert planned.json()["status"] == "PLAN_CREATED"
    assert planned.json()["plan"]["summary"]

    ran = client.post(f"/jobs/{job_id}/orchestrate")
    assert ran.status_code == 200
    assert ran.json()["status"] == "COMPLETED"

    files = client.get(f"/jobs/{job_id}/workspace").json()["files"]
    assert "app/main.py" in files
    assert "tests/test_health.py" in files
    assert "README.md" in files
    main = client.get(f"/jobs/{job_id}/workspace/files", params={"path": "app/main.py"})
    assert main.status_code == 200
    assert '"status"' in main.json()["content"]
    assert "ok" in main.json()["content"]

    tests = client.post(f"/jobs/{job_id}/execute/tests", json={})
    assert tests.status_code == 200
    assert tests.json()["result"]["passed"] is True

    report = client.get(f"/jobs/{job_id}/report")
    assert report.status_code == 200
    markdown = report.json()["markdown"]
    assert "Original Request" in markdown
    assert "chain of thought" not in markdown.lower()
    assert report.json()["written"] is True
