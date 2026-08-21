from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import RuntimeProfile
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


def test_report_markdown_has_required_headings(tmp_path: Path) -> None:
    client = _client(tmp_path)
    job_id = client.post("/jobs", json={"title": "Health API"}).json()["job_id"]
    response = client.get(f"/jobs/{job_id}/report")
    assert response.status_code == 200
    markdown = response.json()["markdown"]
    assert "Original Request" in markdown
    assert "Planning Route" in markdown
    assert "chain of thought" not in markdown.lower()
    assert response.json()["written"] is False
