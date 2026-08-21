from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from breach_execution.errors import CommandDeniedError

_ENV_KEEP = frozenset(
    {
        "PATH",
        "PATHEXT",
        "SYSTEMROOT",
        "WINDIR",
        "LANG",
        "LC_ALL",
        "LC_CTYPE",
        "HOME",
        "USERPROFILE",
        "TMPDIR",
        "TMP",
        "TEMP",
        "TERM",
        "PYTHONIOENCODING",
    }
)


def resolve_argv(argv: list[str]) -> list[str]:
    name = Path(argv[0]).name.lower()
    rest = argv[1:]
    if name in {"python", "python3"}:
        return [sys.executable, *rest]
    if name == "pytest":
        return [sys.executable, "-m", "pytest", *rest]
    found = shutil.which(argv[0])
    if found is None:
        raise CommandDeniedError(f"command not found: {argv[0]}")
    return [found, *rest]


def sanitized_env(*, network_disabled: bool) -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if key.upper() in _ENV_KEEP}
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    if network_disabled:
        env.pop("HTTP_PROXY", None)
        env.pop("HTTPS_PROXY", None)
        env.pop("ALL_PROXY", None)
        env.pop("http_proxy", None)
        env.pop("https_proxy", None)
        env["NO_PROXY"] = "*"
    return env
