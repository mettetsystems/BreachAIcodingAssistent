from __future__ import annotations

import sys
from pathlib import Path

from breach_cli.build import ensure_python_environment, ensure_web_dependencies
from breach_cli.process import npm_executable, run_command
from breach_cli.repo import with_pythonpath

RUFF_PATHS = (
    "packages",
    "adapters",
    "apps/api",
    "tests",
    "scripts",
)


def cmd_test(repo: Path) -> int:
    env = with_pythonpath(repo)
    setup = ensure_python_environment(repo)
    if setup != 0:
        return setup
    steps: list[list[str]] = [
        [sys.executable, "-m", "ruff", "check", *RUFF_PATHS],
        [sys.executable, "-m", "mypy"],
        [sys.executable, "-m", "pytest"],
    ]
    for command in steps:
        code = run_command(command, cwd=repo, env=env)
        if code != 0:
            return code

    web = repo / "apps" / "web"
    web_code = ensure_web_dependencies(repo)
    if web_code != 0:
        return web_code
    frontend_steps = (
        [npm_executable(), "run", "lint"],
        [npm_executable(), "run", "typecheck"],
        [npm_executable(), "run", "test"],
        [npm_executable(), "run", "build"],
    )
    for command in frontend_steps:
        code = run_command(command, cwd=web, env=env)
        if code != 0:
            return code
    return 0
