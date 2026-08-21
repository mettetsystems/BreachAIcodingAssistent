from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import ComponentStatus, RuntimeProfile
from breach_hardware import MockContainerRuntime, MockHardwareProvider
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
        switchyard_base_url=None,
        promptpiper_base_url=None,
    )
    app = create_app(
        config=config,
        path_provider=MockPathProvider(tmp_path / "Documents"),
        job_service=JobService(
            MemoryJobRepository(),
            MemoryEventRepository(),
            MemoryStorageHealth(),
        ),
        hardware_provider=MockHardwareProvider(),
        container_runtime=MockContainerRuntime(available=False),
    )
    return TestClient(app)


def test_health_returns_ok(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "breach-sde-api"
    assert payload["profile"] == "cpu"
    assert payload["local_only"] is True
    assert "version" in payload
    assert "timestamp" in payload


def test_system_health_uses_placeholders_and_data_root(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/health/system")
    assert response.status_code == 200
    payload = response.json()
    assert payload["api"] == "ok"
    assert payload["storage"] == ComponentStatus.OK.value
    assert payload["models"] == ComponentStatus.NOT_CONFIGURED.value
    assert payload["gpu"] == ComponentStatus.NOT_CONFIGURED.value
    assert payload["container_runtime"] == ComponentStatus.NOT_CONFIGURED.value
    assert payload["suggested_profile"] == "cpu"
    assert payload["promptpiper"] == ComponentStatus.NOT_CONFIGURED.value
    assert payload["switchyard"] == ComponentStatus.NOT_CONFIGURED.value
    assert payload["coding_network"] == "disabled"
    assert payload["testing_network"] == "disabled"
    assert payload["dependency_download"] is False
    assert payload["data_root"].endswith("BreachSDE")
    assert "Documents" in payload["data_root"]
