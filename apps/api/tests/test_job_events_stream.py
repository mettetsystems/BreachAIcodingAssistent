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


def test_pause_resume_and_cancel(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
    for target in (
        JobStatus.PROMPT_IMPORTED.value,
        JobStatus.VALIDATED.value,
        JobStatus.PLANNING.value,
    ):
        moved = client.post(f"/jobs/{job_id}/transition", json={"target": target})
        assert moved.status_code == 200
    paused = client.post(f"/jobs/{job_id}/pause")
    assert paused.status_code == 200
    assert paused.json()["status"] == JobStatus.PAUSED.value
    resumed = client.post(f"/jobs/{job_id}/resume")
    assert resumed.status_code == 200
    assert resumed.json()["status"] == JobStatus.PLANNING.value
    cancelled = client.post(f"/jobs/{job_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == JobStatus.CANCELLED.value


def test_event_stream_emits_existing_events(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
    with client.stream("GET", f"/jobs/{job_id}/events/stream?once=true") as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
        chunks: list[str] = []
        for line in response.iter_lines():
            chunks.append(line)
            joined = "\n".join(chunks)
            if "JOB_CREATED" in joined:
                break
    assert any("JOB_CREATED" in line for line in chunks)
