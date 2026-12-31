from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import (
    AppConfig,
    MockPathProvider,
    apply_profile_file,
    find_repo_root,
)
from breach_domain import ModelRole, RuntimeProfile
from breach_hardware import MockContainerRuntime, MockHardwareProvider, suggest_profile
from breach_hardware.mock import default_mock_profile
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


def test_software_default_profile_is_cpu() -> None:
    config = AppConfig(models={}, gpu_role_mapping={})
    assert config.profile is RuntimeProfile.CPU
    assert config.local_only is True


def test_single_gpu_profile_is_one_endpoint_and_empty_mapping() -> None:
    root = find_repo_root()
    assert root is not None
    config = apply_profile_file(
        AppConfig(profile=RuntimeProfile.SINGLE_GPU, models={}, gpu_role_mapping={}),
        root / "infra" / "profiles",
    )
    assert config.profile is RuntimeProfile.SINGLE_GPU
    urls = {endpoint.base_url for endpoint in config.models.values()}
    assert urls == {"http://127.0.0.1:8088/v1"}
    assert set(config.models) >= {"planner", "coder", "reviewer"}
    assert config.gpu_role_mapping == {}


def test_dual_nvidia_mapping_is_yaml_not_detection() -> None:
    root = find_repo_root()
    assert root is not None
    config = apply_profile_file(
        AppConfig(profile=RuntimeProfile.DUAL_NVIDIA, models={}, gpu_role_mapping={}),
        root / "infra" / "profiles",
    )
    assert ModelRole.CLASSIFIER in config.gpu_role_mapping["RTX 2070 Super"]
    assert ModelRole.ORCHESTRATOR in config.gpu_role_mapping["RTX 2070 Super"]
    assert ModelRole.CODER in config.gpu_role_mapping["RTX 5090"]
    assert config.models["classifier"].base_url == "http://127.0.0.1:8088/v1"
    assert config.models["coder"].base_url == "http://127.0.0.1:8088/v1"
    hardware = default_mock_profile()
    assert suggest_profile(hardware) is RuntimeProfile.CPU
    assert config.profile is RuntimeProfile.DUAL_NVIDIA


def test_models_endpoint_exposes_dual_gpu_mapping_without_gpu(tmp_path: Path) -> None:
    root = find_repo_root()
    assert root is not None
    config = apply_profile_file(
        AppConfig(profile=RuntimeProfile.DUAL_NVIDIA, models={}, gpu_role_mapping={}),
        root / "infra" / "profiles",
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
    payload = TestClient(app).get("/models").json()
    assert payload["gpu_role_mapping"]["RTX 5090"] == [
        ModelRole.PLANNER.value,
        ModelRole.CODER.value,
        ModelRole.REVIEWER.value,
    ]
