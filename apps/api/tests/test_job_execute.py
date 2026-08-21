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


def _workspace_job(client: TestClient) -> str:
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
    assert client.post(f"/jobs/{job_id}/workspace").status_code == 200
    return job_id


def test_execute_command_tests_and_deny(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = _workspace_job(client)
    ran = client.post(
        f"/jobs/{job_id}/execute/command",
        json={"argv": ["python", "-c", "print('ok')"]},
    )
    assert ran.status_code == 200
    assert ran.json()["result"]["exit_code"] == 0
    client.post(
        f"/jobs/{job_id}/workspace/files",
        json={"path": "test_health.py", "content": "def test_ok():\n    assert True\n"},
    )
    tests = client.post(f"/jobs/{job_id}/execute/tests", json={"timeout_seconds": 30})
    assert tests.status_code == 200
    assert tests.json()["result"]["passed"] is True
    stored = client.get(f"/jobs/{job_id}/execute/tests")
    assert stored.json()["result"]["passed"] is True
    denied = client.post(
        f"/jobs/{job_id}/execute/command",
        json={"argv": ["curl", "https://example.com"]},
    )
    assert denied.status_code == 409
    patch = client.post(
        f"/jobs/{job_id}/execute/patch",
        json={
            "diff": (
                "--- a/test_health.py\n"
                "+++ b/test_health.py\n"
                "@@ -1,2 +1,2 @@\n"
                " def test_ok():\n"
                "-    assert True\n"
                "+    assert 1 == 1\n"
            )
        },
    )
    assert patch.status_code == 200
    assert patch.json()["changed"] == ["test_health.py"]
