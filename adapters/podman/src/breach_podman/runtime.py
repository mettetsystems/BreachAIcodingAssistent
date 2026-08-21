from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path

from breach_hardware.errors import PrivilegedContainersForbidden, RuntimeUnavailable
from breach_hardware.runtime import RuntimeInfo

CommandRunner = Callable[[Sequence[str]], subprocess.CompletedProcess[str]]
Which = Callable[[str], str | None]


def _reject_privileged(flags: Sequence[str]) -> None:
    if any(flag == "--privileged" or flag.startswith("--privileged=") for flag in flags):
        raise PrivilegedContainersForbidden("privileged containers are not allowed")


def _default_runner(argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 — argv list, not shell
        list(argv),
        check=False,
        capture_output=True,
        text=True,
        timeout=15,
    )


class PodmanRuntime:
    def __init__(
        self,
        *,
        executable: str | None = None,
        which: Which | None = None,
        runner: CommandRunner | None = None,
    ) -> None:
        self._explicit = executable
        self._which = which or shutil.which
        self._runner = runner or _default_runner

    def _resolve(self) -> str | None:
        if self._explicit is not None:
            return self._explicit
        return self._which("podman")

    def available(self) -> bool:
        return self._resolve() is not None

    async def inspect(self) -> RuntimeInfo:
        executable = self._resolve()
        if executable is None:
            return RuntimeInfo(engine="podman", available=False)
        completed = self._runner([executable, "--version"])
        if completed.returncode != 0:
            return RuntimeInfo(engine="podman", available=False)
        version = completed.stdout.strip() or None
        return RuntimeInfo(engine="podman", available=True, version=version, rootless=None)

    def compose_argv(self, compose_file: Path, extra: Sequence[str]) -> list[str]:
        _reject_privileged(extra)
        executable = self._resolve()
        if executable is None:
            raise RuntimeUnavailable("podman not found")
        return [executable, "compose", "-f", str(compose_file), *extra]
