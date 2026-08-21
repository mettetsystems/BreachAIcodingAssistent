from __future__ import annotations

import sys
from pathlib import Path

from breach_cli.process import npm_executable, run_command
from breach_cli.repo import with_pythonpath

EDITABLE_PACKAGES = (
    Path("packages") / "breach-domain",
    Path("packages") / "breach-config",
    Path("packages") / "breach-events",
    Path("packages") / "breach-storage",
    Path("packages") / "breach-prompts",
    Path("packages") / "breach-models",
    Path("packages") / "breach-planning",
    Path("packages") / "breach-workspace",
    Path("packages") / "breach-context",
    Path("packages") / "breach-execution",
    Path("packages") / "breach-orchestration",
    Path("packages") / "breach-agents",
    Path("packages") / "breach-hardware",
    Path("packages") / "breach-reporting",
    Path("adapters") / "filesystem",
    Path("adapters") / "sqlite",
    Path("adapters") / "promptpiper",
    Path("adapters") / "openai_compatible",
    Path("adapters") / "switchyard",
    Path("adapters") / "nvidia",
    Path("adapters") / "podman",
    Path("packages") / "breach-cli",
    Path("apps") / "api",
)

DEV_TOOLS = (
    "ruff>=0.8",
    "mypy>=1.13",
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
    "httpx>=0.27",
    "types-PyYAML>=6.0",
)


def ensure_python_environment(repo: Path) -> int:
    args = [sys.executable, "-m", "pip", "install", *DEV_TOOLS]
    for relative in EDITABLE_PACKAGES:
        args.extend(["-e", str(repo / relative)])
    return run_command(args, cwd=repo, env=with_pythonpath(repo))


def ensure_web_dependencies(repo: Path) -> int:
    web = repo / "apps" / "web"
    return run_command([npm_executable(), "install"], cwd=web)


def cmd_build(repo: Path) -> int:
    code = ensure_python_environment(repo)
    if code != 0:
        return code
    web_code = ensure_web_dependencies(repo)
    if web_code != 0:
        return web_code
    return run_command([npm_executable(), "run", "build"], cwd=repo / "apps" / "web")
