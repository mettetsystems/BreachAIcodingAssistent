from pathlib import Path

from breach_config import (
    APP_DIR_NAME,
    JOBS_DIR_NAME,
    AppConfig,
    MockPathProvider,
    apply_profile_file,
    data_root_from_documents,
    find_repo_root,
    jobs_root,
    resolve_data_root,
    sqlite_path,
)
from breach_domain import ModelRole, RuntimeProfile


def test_mock_path_provider_builds_portable_paths(tmp_path: Path) -> None:
    documents = tmp_path / "Documents"
    provider = MockPathProvider(documents)
    root = resolve_data_root(provider)
    assert root == documents / APP_DIR_NAME
    assert jobs_root(root) == documents / APP_DIR_NAME / JOBS_DIR_NAME
    assert sqlite_path(root) == root / "state" / "breach.sqlite"
    assert data_root_from_documents(documents) == root


def test_data_root_override_wins(tmp_path: Path) -> None:
    provider = MockPathProvider(tmp_path / "Documents")
    override = tmp_path / "custom-data"
    assert resolve_data_root(provider, override) == override


def test_app_config_defaults_are_cpu_and_local() -> None:
    config = AppConfig(
        profile=RuntimeProfile.CPU,
        local_only=True,
        models={},
        gpu_role_mapping={},
    )
    runtime = config.to_runtime_configuration()
    assert runtime.profile is RuntimeProfile.CPU
    assert runtime.local_only is True
    assert runtime.max_agent_concurrency == 2
    assert runtime.max_task_repairs == 3
    assert runtime.network.coding_network == "disabled"
    assert runtime.network.testing_network == "disabled"


def test_dual_nvidia_profile_is_configuration_not_logic(tmp_path: Path) -> None:
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    (profiles / "dual-nvidia.yaml").write_text(
        """
profile: dual-nvidia
models:
  classifier:
    base_url: http://127.0.0.1:18782/v1
    model: qwen-orchestrator
    role: CLASSIFIER
  coder:
    base_url: http://127.0.0.1:18783/v1
    model: qwen-coder
    role: CODER
gpu_role_mapping:
  RTX 2070 Super:
    - CLASSIFIER
    - ORCHESTRATOR
  RTX 5090:
    - PLANNER
    - CODER
    - REVIEWER
""",
        encoding="utf-8",
    )
    config = apply_profile_file(
        AppConfig(profile=RuntimeProfile.DUAL_NVIDIA, models={}, gpu_role_mapping={}),
        profiles,
    )
    assert config.models["coder"].role is ModelRole.CODER
    assert ModelRole.CLASSIFIER in config.gpu_role_mapping["RTX 2070 Super"]
    assert ModelRole.CODER in config.gpu_role_mapping["RTX 5090"]


def test_resolved_data_root_uses_provider(tmp_path: Path) -> None:
    provider = MockPathProvider(tmp_path / "Documents")
    config = AppConfig(data_root=None, models={}, gpu_role_mapping={})
    assert config.resolved_data_root(provider) == tmp_path / "Documents" / APP_DIR_NAME


def test_shipped_profiles_are_yaml_not_code() -> None:
    root = find_repo_root()
    assert root is not None
    profiles = root / "infra" / "profiles"
    for name in ("cpu", "single-gpu", "dual-nvidia", "external-endpoints"):
        assert (profiles / f"{name}.yaml").is_file()
    dual = apply_profile_file(
        AppConfig(profile=RuntimeProfile.DUAL_NVIDIA, models={}, gpu_role_mapping={}),
        profiles,
    )
    assert ModelRole.CLASSIFIER in dual.gpu_role_mapping["RTX 2070 Super"]
    assert ModelRole.CODER in dual.gpu_role_mapping["RTX 5090"]
    cpu = apply_profile_file(
        AppConfig(profile=RuntimeProfile.CPU, models={}, gpu_role_mapping={}),
        profiles,
    )
    assert cpu.gpu_role_mapping == {}
