from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from breach_domain import HardwareProfile
from breach_hardware.errors import PrivilegedContainersForbidden
from breach_hardware.runtime import RuntimeInfo


def default_mock_profile() -> HardwareProfile:
    return HardwareProfile(
        architecture="x86_64",
        cpu_model="mock-cpu",
        cpu_cores=8,
        ram_bytes=16 * 1024**3,
        disk_free_bytes=100 * 1024**3,
        gpus=[],
        driver=None,
        container_engine=None,
    )


class MockHardwareProvider:
    def __init__(self, profile: HardwareProfile | None = None) -> None:
        self.profile = profile if profile is not None else default_mock_profile()

    async def detect(self) -> HardwareProfile:
        return self.profile


class MockContainerRuntime:
    def __init__(
        self,
        *,
        available: bool = False,
        version: str | None = None,
        rootless: bool | None = True,
    ) -> None:
        self._available = available
        self._version = version
        self._rootless = rootless
        self.compose_calls: list[tuple[Path, tuple[str, ...]]] = []

    def available(self) -> bool:
        return self._available

    async def inspect(self) -> RuntimeInfo:
        return RuntimeInfo(
            engine="podman",
            available=self._available,
            version=self._version,
            rootless=self._rootless if self._available else None,
        )

    def compose_argv(self, compose_file: Path, extra: Sequence[str]) -> list[str]:
        if any(flag == "--privileged" or flag.startswith("--privileged=") for flag in extra):
            raise PrivilegedContainersForbidden("privileged containers are not allowed")
        self.compose_calls.append((compose_file, tuple(extra)))
        return ["podman", "compose", "-f", str(compose_file), *extra]
