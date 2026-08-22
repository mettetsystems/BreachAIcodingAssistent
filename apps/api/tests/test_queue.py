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
        max_job_concurrency=1,
        queue_worker_enabled=False,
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


def test_enqueue_list_and_dequeue(tmp_path: Path) -> None:
    client = _client(tmp_path)
    prompt = client.post(
        "/prompts/manual",
        json={"title": "Queued API", "optimized_prompt": "Build a health API"},
    )
    assert prompt.status_code == 200
    prompt_id = prompt.json()["prompt_id"]
    started = client.post(f"/prompts/{prompt_id}/jobs", json={"queue": True})
    assert started.status_code == 200
    job = started.json()["job"]
    assert job["status"] == JobStatus.QUEUED.value
    assert job["auto_run"] is True
    listed = client.get("/queue")
    assert listed.status_code == 200
    assert listed.json()[0]["job_id"] == job["job_id"]
    removed = client.delete(f"/jobs/{job['job_id']}/queue")
    assert removed.status_code == 200
    assert removed.json()["status"] == JobStatus.VALIDATED.value
    assert client.get("/queue").json() == []


def test_enqueue_existing_job(tmp_path: Path) -> None:
    client = _client(tmp_path)
    prompt = client.post(
        "/prompts/manual",
        json={"title": "Later queue", "optimized_prompt": "objective"},
    )
    prompt_id = prompt.json()["prompt_id"]
    started = client.post(f"/prompts/{prompt_id}/jobs", json={"queue": False})
    job_id = started.json()["job"]["job_id"]
    assert started.json()["job"]["status"] == JobStatus.PROMPT_IMPORTED.value
    queued = client.post(f"/jobs/{job_id}/queue")
    assert queued.status_code == 200
    assert queued.json()["status"] == JobStatus.QUEUED.value
