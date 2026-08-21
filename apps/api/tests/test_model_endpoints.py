from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider, ModelEndpoint
from breach_domain import ComponentStatus, ModelRole, RuntimeProfile
from breach_models import registry_from_mocks
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


def _client(tmp_path: Path, *, with_models: bool = False) -> TestClient:
    models = {}
    mapping: dict[str, list[ModelRole]] = {}
    registry = None
    if with_models:
        models = {
            "coder": ModelEndpoint(
                base_url="http://127.0.0.1:8000/v1",
                model="qwen-coder",
                role=ModelRole.CODER,
            )
        }
        mapping = {"RTX 5090": [ModelRole.CODER]}
        registry = registry_from_mocks({"coder": (ModelRole.CODER, "qwen-coder")})
    config = AppConfig(
        profile=RuntimeProfile.CPU,
        local_only=True,
        models=models,
        gpu_role_mapping=mapping,
    )
    app = create_app(
        config=config,
        path_provider=MockPathProvider(tmp_path / "Documents"),
        job_service=JobService(
            MemoryJobRepository(),
            MemoryEventRepository(),
            MemoryStorageHealth(),
        ),
        model_registry=registry,
    )
    return TestClient(app)


def test_models_empty_when_not_configured(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/models")
    assert response.status_code == 200
    payload = response.json()
    assert payload["endpoints"] == []
    assert payload["gpu_role_mapping"] == {}
    health = client.get("/health/system")
    assert health.json()["models"] == ComponentStatus.NOT_CONFIGURED.value


def test_models_probe_uses_injected_mock(tmp_path: Path) -> None:
    client = _client(tmp_path, with_models=True)
    response = client.get("/models")
    assert response.status_code == 200
    payload = response.json()
    assert payload["endpoints"][0]["role"] == ModelRole.CODER.value
    assert payload["endpoints"][0]["status"] == ComponentStatus.OK.value
    assert payload["gpu_role_mapping"]["RTX 5090"] == [ModelRole.CODER.value]
    health = client.get("/health/system")
    assert health.json()["models"] == ComponentStatus.OK.value
