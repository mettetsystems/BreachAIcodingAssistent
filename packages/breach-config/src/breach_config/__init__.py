from typing import TYPE_CHECKING

from breach_config.paths import (
    APP_DIR_NAME,
    JOBS_DIR_NAME,
    MockPathProvider,
    PathProvider,
    data_root_from_documents,
    jobs_root,
    resolve_data_root,
    run_dir,
    sqlite_path,
)
from breach_config.repo import default_profiles_dir, find_repo_root

if TYPE_CHECKING:
    from breach_config.settings import (
        AppConfig,
        ModelEndpoint,
        NetworkPolicySettings,
        apply_profile_file,
        load_app_config,
        load_profile_mapping,
    )

_SETTINGS_EXPORTS = frozenset(
    {
        "AppConfig",
        "ModelEndpoint",
        "NetworkPolicySettings",
        "apply_profile_file",
        "load_app_config",
        "load_profile_mapping",
    }
)


def __getattr__(name: str) -> object:
    if name in _SETTINGS_EXPORTS:
        from breach_config import settings as _settings

        return getattr(_settings, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "APP_DIR_NAME",
    "JOBS_DIR_NAME",
    "AppConfig",
    "MockPathProvider",
    "ModelEndpoint",
    "NetworkPolicySettings",
    "PathProvider",
    "apply_profile_file",
    "data_root_from_documents",
    "default_profiles_dir",
    "find_repo_root",
    "jobs_root",
    "load_app_config",
    "load_profile_mapping",
    "resolve_data_root",
    "run_dir",
    "sqlite_path",
]
