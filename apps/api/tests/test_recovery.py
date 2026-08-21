from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import JobStatus, RuntimeProfile


def test_startup_recovers_in_flight_sqlite_jobs(tmp_path: Path) -> None:
    provider = MockPathProvider(tmp_path / "Documents")
    config = AppConfig(
        profile=RuntimeProfile.CPU,
        local_only=True,
        models={},
        gpu_role_mapping={},
    )
    app = create_app(config=config, path_provider=provider)
    with TestClient(app) as client:
        job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
        for target in (
            JobStatus.PROMPT_IMPORTED.value,
            JobStatus.VALIDATED.value,
            JobStatus.PLANNING.value,
        ):
            response = client.post(
                f"/jobs/{job_id}/transition", json={"target": target}
            )
            assert response.status_code == 200

    restarted = create_app(config=config, path_provider=provider)
    with TestClient(restarted) as client:
        loaded = client.get(f"/jobs/{job_id}")
        assert loaded.status_code == 200
        payload = loaded.json()
        assert payload["status"] == JobStatus.PAUSED.value
        assert payload["paused_from"] == JobStatus.PLANNING.value
