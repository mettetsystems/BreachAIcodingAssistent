from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from breach_config.paths import PathProvider, resolve_data_root
from breach_domain import (
    ModelRole,
    NetworkPolicy,
    PlanningMode,
    RuntimeConfiguration,
    RuntimeProfile,
)

NetworkMode = Literal["optional", "disabled", "enabled"]


class ModelEndpoint(BaseModel):
    base_url: str
    model: str
    role: ModelRole


class NetworkPolicySettings(BaseModel):
    planning_network: NetworkMode = "optional"
    coding_network: NetworkMode = "disabled"
    testing_network: NetworkMode = "disabled"
    dependency_download: bool = False

    def to_domain(self) -> NetworkPolicy:
        return NetworkPolicy(
            planning_network=self.planning_network,
            coding_network=self.coding_network,
            testing_network=self.testing_network,
            dependency_download=self.dependency_download,
        )


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="BREACH_",
        env_nested_delimiter="__",
        extra="ignore",
        populate_by_name=True,
    )

    profile: RuntimeProfile = RuntimeProfile.CPU
    local_only: bool = True
    planning_mode: PlanningMode = PlanningMode.LOCAL
    max_agent_concurrency: int = Field(default=2, ge=1)
    max_task_repairs: int = Field(default=3, ge=0)
    data_root: Path | None = None
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=18780, ge=1, le=65535)
    web_origin: str = "http://127.0.0.1:18781"
    switchyard_base_url: str | None = None
    promptpiper_base_url: str | None = None
    promptpiper_registry_root: Path | None = None
    promptpiper_artifact_root: Path | None = None
    models: dict[str, ModelEndpoint] = Field(default_factory=dict)
    gpu_role_mapping: dict[str, list[ModelRole]] = Field(default_factory=dict)
    network: NetworkPolicySettings = Field(default_factory=NetworkPolicySettings)

    def resolved_data_root(self, provider: PathProvider) -> Path:
        return resolve_data_root(provider, self.data_root)

    def to_runtime_configuration(self) -> RuntimeConfiguration:
        return RuntimeConfiguration(
            profile=self.profile,
            local_only=self.local_only,
            planning_mode=self.planning_mode,
            max_agent_concurrency=self.max_agent_concurrency,
            max_task_repairs=self.max_task_repairs,
            network=self.network.to_domain(),
        )


def find_repo_root(start: Path | None = None) -> Path | None:
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        marker = candidate / "pyproject.toml"
        if marker.is_file() and 'name = "breach-sde"' in marker.read_text(encoding="utf-8"):
            return candidate
    return None


def default_profiles_dir(repo_root: Path | None = None) -> Path | None:
    root = repo_root if repo_root is not None else find_repo_root()
    if root is None:
        return None
    path = root / "infra" / "profiles"
    return path if path.is_dir() else None


def load_profile_mapping(profiles_dir: Path, profile: RuntimeProfile) -> dict[str, Any]:
    path = profiles_dir / f"{profile.value}.yaml"
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}
    if not isinstance(loaded, dict):
        raise ValueError(f"Profile {path} must contain a mapping")
    return loaded


def _endpoints_from_mapping(raw: Mapping[str, Any]) -> dict[str, ModelEndpoint]:
    models = raw.get("models") or {}
    if not isinstance(models, dict):
        raise ValueError("profile models must be a mapping")
    return {name: ModelEndpoint.model_validate(body) for name, body in models.items()}


def _gpu_mapping_from_profile(raw: Mapping[str, Any]) -> dict[str, list[ModelRole]]:
    mapping = raw.get("gpu_role_mapping") or {}
    if not isinstance(mapping, dict):
        raise ValueError("gpu_role_mapping must be a mapping")
    return {str(gpu): [ModelRole(role) for role in roles] for gpu, roles in mapping.items()}


def apply_profile_file(config: AppConfig, profiles_dir: Path) -> AppConfig:
    raw = load_profile_mapping(profiles_dir, config.profile)
    updates: dict[str, Any] = {}
    if not config.models:
        updates["models"] = _endpoints_from_mapping(raw)
    if not config.gpu_role_mapping:
        updates["gpu_role_mapping"] = _gpu_mapping_from_profile(raw)
    if updates:
        return config.model_copy(update=updates)
    return config


def load_app_config(
    *,
    repo_root: Path | None = None,
    profiles_dir: Path | None = None,
    env_file: Path | None = None,
) -> AppConfig:
    root = repo_root if repo_root is not None else find_repo_root()
    chosen_env = env_file
    if chosen_env is None and root is not None:
        candidate = root / ".env"
        if candidate.is_file():
            chosen_env = candidate
    config = AppConfig(_env_file=chosen_env) if chosen_env is not None else AppConfig()
    resolved_profiles = profiles_dir or default_profiles_dir(root)
    if resolved_profiles is not None:
        config = apply_profile_file(config, resolved_profiles)
    return config
