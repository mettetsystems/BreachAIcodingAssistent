from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import GpuDevice, ModelRole, RuntimeProfile
from breach_hardware import MockContainerRuntime, MockHardwareProvider
from breach_hardware.mock import default_mock_profile
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


def _client(
    tmp_path: Path,
    *,
    config: AppConfig | None = None,
    hardware: MockHardwareProvider | None = None,
    runtime: MockContainerRuntime | None = None,
) -> TestClient:
    resolved = config or AppConfig(
        profile=RuntimeProfile.CPU,
        local_only=True,
        models={},
        gpu_role_mapping={},
    )
    app = create_app(
        config=resolved,
        path_provider=MockPathProvider(tmp_path / "Documents"),
        job_service=JobService(
            MemoryJobRepository(),
            MemoryEventRepository(),
            MemoryStorageHealth(),
        ),
        hardware_provider=hardware or MockHardwareProvider(),
        container_runtime=runtime or MockContainerRuntime(available=False),
    )
    return TestClient(app)


def test_hardware_report_uses_config_mapping_not_detection(tmp_path: Path) -> None:
    mapping = {
        "RTX 2070 Super": [ModelRole.CLASSIFIER, ModelRole.ORCHESTRATOR],
        "RTX 5090": [ModelRole.PLANNER, ModelRole.CODER, ModelRole.REVIEWER],
    }
    config = AppConfig(
        profile=RuntimeProfile.DUAL_NVIDIA,
        local_only=True,
        models={},
        gpu_role_mapping=mapping,
        max_agent_concurrency=2,
    )
    hardware = MockHardwareProvider(
        default_mock_profile().model_copy(
            update={
                "gpus": [
                    GpuDevice(name="RTX 2070 Super", index=0, vram_mib=8192),
                    GpuDevice(name="RTX 5090", index=1, vram_mib=32607),
                ],
            }
        )
    )
    client = _client(
        tmp_path,
        config=config,
        hardware=hardware,
        runtime=MockContainerRuntime(available=True, version="podman version 5.4.0"),
    )
    response = client.get("/hardware")
    assert response.status_code == 200
    payload = response.json()
    assert payload["suggested_profile"] == "dual-nvidia"
    assert payload["configured_profile"] == "dual-nvidia"
    assert payload["gpu_role_mapping"]["RTX 5090"] == [
        ModelRole.PLANNER.value,
        ModelRole.CODER.value,
        ModelRole.REVIEWER.value,
    ]
    assert payload["recommended_concurrency"] == 2
    assert payload["configured_concurrency"] == 2
    assert payload["container_available"] is True
    assert payload["gpus"][0]["name"] == "RTX 2070 Super"


def test_cpu_hardware_does_not_raise_concurrency(tmp_path: Path) -> None:
    config = AppConfig(
        profile=RuntimeProfile.CPU,
        local_only=True,
        models={},
        gpu_role_mapping={},
        max_agent_concurrency=4,
    )
    client = _client(tmp_path, config=config)
    payload = client.get("/hardware").json()
    assert payload["suggested_profile"] == "cpu"
    assert payload["recommended_concurrency"] == 2
    assert payload["configured_concurrency"] == 4
    assert payload["container_available"] is False
    assert payload["gpus"] == []
