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


def _client(tmp_path: Path, *, local_only: bool = True) -> TestClient:
    config = AppConfig(
        profile=RuntimeProfile.CPU,
        local_only=local_only,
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


def test_settings_are_visible(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/config")
    assert response.status_code == 200
    payload = response.json()
    assert payload["local_only"] is True
    assert payload["coding_network"] == "disabled"
    assert payload["testing_network"] == "disabled"
    assert payload["profile"] == "cpu"


def test_local_only_keeps_coding_network_disabled(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.patch("/config", json={"coding_network": "enabled"})
    assert response.status_code == 200
    assert response.json()["coding_network"] == "disabled"
    assert response.json()["dependency_download"] is False


def test_coding_network_can_enable_when_not_local_only(tmp_path: Path) -> None:
    client = _client(tmp_path, local_only=True)
    response = client.patch(
        "/config",
        json={"local_only": False, "coding_network": "enabled"},
    )
    assert response.status_code == 200
    assert response.json()["local_only"] is False
    assert response.json()["coding_network"] == "enabled"
