from __future__ import annotations

import ast
from pathlib import Path

FORBIDDEN_ROOTS = frozenset(
    {
        "fastapi",
        "sqlalchemy",
        "docker",
        "podman",
        "switchyard",
        "nvidia",
        "openai",
        "uvicorn",
        "httpx",
        "platformdirs",
    }
)

FORBIDDEN_BY_PACKAGE: dict[str, frozenset[str]] = {
    "breach_domain": FORBIDDEN_ROOTS
    | {
        "breach_config",
        "breach_cli",
        "breach_api",
        "breach_filesystem",
        "breach_storage",
        "breach_events",
        "breach_sqlite",
        "sqlite3",
        "breach_prompts",
        "breach_models",
        "breach_planning",
        "breach_workspace",
        "breach_context",
        "breach_execution",
        "breach_orchestration",
        "breach_agents",
        "breach_hardware",
        "breach_nvidia",
        "breach_podman",
        "breach_reporting",
    },
    "breach_config": FORBIDDEN_ROOTS
    | {
        "breach_cli",
        "breach_api",
        "breach_filesystem",
        "breach_sqlite",
        "sqlite3",
        "fastapi",
    },
    "breach_events": FORBIDDEN_ROOTS
    | {
        "breach_storage",
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
    },
    "breach_storage": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "breach_prompts",
        "httpx",
    },
    "breach_prompts": FORBIDDEN_ROOTS
    | {
        "breach_storage",
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "breach_promptpiper",
    },
    "breach_models": FORBIDDEN_ROOTS
    | {
        "breach_storage",
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "breach_openai_compatible",
        "openai",
    },
    "breach_planning": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "breach_switchyard",
        "openai",
    },
    "breach_workspace": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "openai",
    },
    "breach_context": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "breach_storage",
        "openai",
    },
    "breach_execution": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "openai",
        "podman",
        "docker",
    },
    "breach_orchestration": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "openai",
        "breach_openai_compatible",
        "breach_switchyard",
        "podman",
        "docker",
        "breach_agents",
    },
    "breach_agents": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "openai",
        "breach_openai_compatible",
        "breach_switchyard",
        "podman",
        "docker",
    },
    "breach_hardware": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "openai",
        "breach_openai_compatible",
        "breach_switchyard",
        "breach_nvidia",
        "breach_podman",
        "podman",
        "docker",
        "nvidia",
    },
    "breach_reporting": FORBIDDEN_ROOTS
    | {
        "breach_sqlite",
        "sqlite3",
        "fastapi",
        "sqlalchemy",
        "httpx",
        "breach_api",
        "openai",
        "breach_openai_compatible",
        "breach_switchyard",
        "breach_nvidia",
        "breach_podman",
        "podman",
        "docker",
        "nvidia",
    },
}

PACKAGE_ROOTS = {
    "breach_domain": Path("packages/breach-domain/src/breach_domain"),
    "breach_config": Path("packages/breach-config/src/breach_config"),
    "breach_events": Path("packages/breach-events/src/breach_events"),
    "breach_storage": Path("packages/breach-storage/src/breach_storage"),
    "breach_prompts": Path("packages/breach-prompts/src/breach_prompts"),
    "breach_models": Path("packages/breach-models/src/breach_models"),
    "breach_planning": Path("packages/breach-planning/src/breach_planning"),
    "breach_workspace": Path("packages/breach-workspace/src/breach_workspace"),
    "breach_context": Path("packages/breach-context/src/breach_context"),
    "breach_execution": Path("packages/breach-execution/src/breach_execution"),
    "breach_orchestration": Path("packages/breach-orchestration/src/breach_orchestration"),
    "breach_agents": Path("packages/breach-agents/src/breach_agents"),
    "breach_hardware": Path("packages/breach-hardware/src/breach_hardware"),
    "breach_reporting": Path("packages/breach-reporting/src/breach_reporting"),
}


def _imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".", maxsplit=1)[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".", maxsplit=1)[0])
    return names


def test_packages_do_not_import_infrastructure() -> None:
    violations: list[str] = []
    for package, root in PACKAGE_ROOTS.items():
        if not root.exists():
            continue
        forbidden = FORBIDDEN_BY_PACKAGE[package]
        for source in root.rglob("*.py"):
            if source.name == "py.typed":
                continue
            imported = _imported_roots(source)
            bad = sorted(imported & forbidden)
            if bad:
                violations.append(f"{source}: {', '.join(bad)}")
    assert violations == []
