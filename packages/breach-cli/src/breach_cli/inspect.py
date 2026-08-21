from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from breach_cli.repo import require_repo_root
from breach_config import jobs_root, load_app_config, resolve_data_root, sqlite_path
from breach_filesystem import PlatformPathProvider


def cmd_config(repo: Path | None = None) -> int:
    root = repo or require_repo_root()
    config = load_app_config(repo_root=root)
    payload = config.model_dump(mode="json")
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def cmd_models(repo: Path | None = None) -> int:
    root = repo or require_repo_root()
    config = load_app_config(repo_root=root)
    payload = {
        name: endpoint.model_dump(mode="json") for name, endpoint in config.models.items()
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def cmd_doctor(repo: Path | None = None) -> int:
    root = repo or require_repo_root()
    errors: list[str] = []
    warnings: list[str] = []

    if sys.version_info < (3, 12):  # noqa: UP036 — runtime guard for uninstalled wrappers
        errors.append(f"Python 3.12+ required, found {sys.version.split()[0]}")
    else:
        print(f"ok  python {sys.version.split()[0]}")

    try:
        config = load_app_config(repo_root=root)
        print(f"ok  config profile={config.profile.value} local_only={config.local_only}")
        data_root = resolve_data_root(PlatformPathProvider(), config.data_root)
        print(f"ok  data_root={data_root}")
        print(f"ok  sqlite={sqlite_path(data_root)}")
        print(f"ok  jobs_root={jobs_root(data_root)}")
        print(f"ok  models={len(config.models)}")
        print(f"ok  planning_mode={config.planning_mode.value}")
        print(
            "ok  network "
            f"coding={config.network.coding_network} "
            f"testing={config.network.testing_network} "
            f"deps={config.network.dependency_download}"
        )
        from breach_hardware import (
            CompositeHardwareProvider,
            GenericCPUProvider,
            recommend_agent_concurrency,
            suggest_profile,
        )
        from breach_nvidia import NvidiaHardwareProvider
        from breach_podman import PodmanRuntime

        runtime = PodmanRuntime()
        hardware = asyncio.run(
            CompositeHardwareProvider(
                GenericCPUProvider(disk_root=data_root),
                NvidiaHardwareProvider(),
                runtime,
            ).detect()
        )
        print(
            "ok  hardware "
            f"arch={hardware.architecture} cores={hardware.cpu_cores} "
            f"gpus={len(hardware.gpus)} engine={hardware.container_engine or 'none'}"
        )
        suggested = suggest_profile(hardware)
        print(f"ok  suggested_profile={suggested.value} configured={config.profile.value}")
        if suggested is not config.profile:
            warnings.append(
                f"hardware suggests {suggested.value}; configured profile is {config.profile.value}"
            )
        recommended = recommend_agent_concurrency(hardware, config.max_agent_concurrency)
        print(
            "ok  concurrency "
            f"recommended={recommended} configured={config.max_agent_concurrency}"
        )
        if not runtime.available():
            warnings.append("podman not found; compose run is unavailable")
    except Exception as exc:  # noqa: BLE001 — doctor must keep reporting
        errors.append(f"config failed: {exc}")

    from breach_cli.process import node_executable

    node = node_executable()
    if node:
        print(f"ok  node ({node})")
    else:
        warnings.append("node not found; frontend build/test will fail")

    for warning in warnings:
        print(f"warn {warning}")
    for error in errors:
        print(f"error {error}")
    if errors:
        return 1
    print("ok  doctor")
    return 0
