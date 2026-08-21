from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import EventType, JobStatus, RuntimeProfile
from breach_prompts import ManualPromptSource
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


def _client(tmp_path: Path, source: ManualPromptSource | None = None) -> TestClient:
    store = source or ManualPromptSource()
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


def test_manual_prompt_creates_job(tmp_path: Path) -> None:
    client = _client(tmp_path)
    created = client.post(
        "/prompts/manual",
        json={
            "title": "Health API",
            "optimized_prompt": "# Health API\nReturn ok.",
            "prompt_id": "manual-health",
        },
    )
    assert created.status_code == 200
    assert created.json()["prompt_id"] == "manual-health"
    listed = client.get("/prompts")
    assert listed.status_code == 200
    assert listed.json()[0]["prompt_id"] == "manual-health"
    started = client.post("/prompts/manual-health/jobs")
    assert started.status_code == 200
    job = started.json()["job"]
    assert job["status"] == JobStatus.PROMPT_IMPORTED.value
    assert job["prompt_id"] == "manual-health"
    events = client.get(f"/jobs/{job['job_id']}/events")
    assert events.status_code == 200
    types = [item["event_type"] for item in events.json()]
    assert EventType.PROMPT_IMPORTED.value in types
    attached = client.get(f"/jobs/{job['job_id']}/prompt")
    assert attached.status_code == 200
    assert attached.json()["optimized_prompt"].startswith("# Health API")


def test_import_into_existing_job(tmp_path: Path) -> None:
    client = _client(tmp_path)
    client.post(
        "/prompts/manual",
        json={"title": "Health API", "optimized_prompt": "do it", "prompt_id": "manual-health"},
    )
    job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
    imported = client.post(f"/jobs/{job_id}/import", json={"prompt_id": "manual-health"})
    assert imported.status_code == 200
    assert imported.json()["prompt_id"] == "manual-health"
    assert imported.json()["status"] == JobStatus.PROMPT_IMPORTED.value


def test_missing_prompt_not_found(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/prompts/missing").status_code == 404
