"""Repository discovery helpers with no third-party imports.

Used by the CLI bootstrap path (`breach build`) before editable packages and
their dependencies (PyYAML, pydantic, platformdirs, …) are installed.
"""

from __future__ import annotations

from pathlib import Path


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
