from __future__ import annotations

import os
from pathlib import Path

from breach_config.repo import find_repo_root

SRC_RELATIVE = (
    Path("packages") / "breach-domain" / "src",
    Path("packages") / "breach-config" / "src",
    Path("packages") / "breach-events" / "src",
    Path("packages") / "breach-storage" / "src",
    Path("packages") / "breach-prompts" / "src",
    Path("packages") / "breach-models" / "src",
    Path("packages") / "breach-planning" / "src",
    Path("packages") / "breach-workspace" / "src",
    Path("packages") / "breach-context" / "src",
    Path("packages") / "breach-execution" / "src",
    Path("packages") / "breach-orchestration" / "src",
    Path("packages") / "breach-agents" / "src",
    Path("packages") / "breach-hardware" / "src",
    Path("packages") / "breach-reporting" / "src",
    Path("packages") / "breach-cli" / "src",
    Path("adapters") / "filesystem" / "src",
    Path("adapters") / "sqlite" / "src",
    Path("adapters") / "promptpiper" / "src",
    Path("adapters") / "openai_compatible" / "src",
    Path("adapters") / "switchyard" / "src",
    Path("adapters") / "nvidia" / "src",
    Path("adapters") / "podman" / "src",
    Path("apps") / "api" / "src",
)


class RepoNotFoundError(FileNotFoundError):
    pass


def require_repo_root(start: Path | None = None) -> Path:
    root = find_repo_root(start)
    if root is None:
        raise RepoNotFoundError("Not inside a BreachSDE repository")
    return root


def pythonpath_for(repo: Path) -> str:
    parts = [str(repo / relative) for relative in SRC_RELATIVE]
    existing = os.environ.get("PYTHONPATH")
    if existing:
        parts.append(existing)
    return os.pathsep.join(parts)


def with_pythonpath(repo: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = pythonpath_for(repo)
    return env
