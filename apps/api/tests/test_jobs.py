from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import JobStatus, RuntimeProfile
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


def _client(tmp_path: Path) -> TestClient:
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
    )
    return TestClient(app)


def test_create_list_and_transition_job(tmp_path: Path) -> None:
    client = _client(tmp_path)
    created = client.post("/jobs", json={"title": "Health API"})
    assert created.status_code == 200
    job_id = created.json()["job_id"]
    listed = client.get("/jobs")
    assert listed.status_code == 200
    assert listed.json()[0]["job_id"] == job_id
    moved = client.post(
        f"/jobs/{job_id}/transition",
        json={"target": JobStatus.PROMPT_IMPORTED.value},
    )
    assert moved.status_code == 200
    assert moved.json()["status"] == JobStatus.PROMPT_IMPORTED.value
    events = client.get(f"/jobs/{job_id}/events")
    assert events.status_code == 200
    types = [event["event_type"] for event in events.json()]
    assert "JOB_CREATED" in types
    assert "SESSION_CREATED" in types
    assert "PROMPT_IMPORTED" in types or any(
        event["event_type"] == "JOB_STATUS_CHANGED" for event in events.json()
    )
    assert len(events.json()) >= 3


def test_illegal_transition_conflict(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
    response = client.post(
        f"/jobs/{job_id}/transition",
        json={"target": JobStatus.COMPLETED.value},
    )
    assert response.status_code == 409


def test_missing_job_not_found(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/jobs/missing").status_code == 404
