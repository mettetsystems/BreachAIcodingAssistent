from __future__ import annotations

import shutil
import subprocess
from collections.abc import Sequence
from typing import Protocol

from breach_domain import GpuDevice, HardwareProfile


class SmiError(RuntimeError):
    """nvidia-smi ran but did not return inventory."""


class SmiQuery(Protocol):
    def available(self) -> bool: ...

    def run(self, args: Sequence[str]) -> str: ...


def parse_smi_csv(text: str) -> list[GpuDevice]:
    devices: list[GpuDevice] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = [part.strip() for part in stripped.split(",")]
        if len(parts) < 2:
            continue
        index = int(parts[0]) if parts[0].isdigit() else None
        name = parts[1]
        vram_mib: int | None = None
        if len(parts) >= 3:
            token = parts[2].split()[0]
            if token.isdigit():
                vram_mib = int(token)
        devices.append(GpuDevice(name=name, index=index, vram_mib=vram_mib))
    return devices


def _gpu_only_profile(*, gpus: list[GpuDevice], driver: str | None) -> HardwareProfile:
    return HardwareProfile(
        architecture="unknown",
        cpu_model="unspecified",
        cpu_cores=1,
        ram_bytes=0,
        disk_free_bytes=0,
        gpus=gpus,
        driver=driver,
        container_engine=None,
    )


class NvidiaHardwareProvider:
    def __init__(self, query: SmiQuery | None = None) -> None:
        self._query = query if query is not None else _DefaultSmiQuery()

    async def detect(self) -> HardwareProfile:
        if not self._query.available():
            return _gpu_only_profile(gpus=[], driver=None)
        try:
            inventory = self._query.run(
                [
                    "--query-gpu=index,name,memory.total",
                    "--format=csv,noheader,nounits",
                ]
            )
            driver_text = self._query.run(
                ["--query-gpu=driver_version", "--format=csv,noheader"]
            )
        except SmiError:
            return _gpu_only_profile(gpus=[], driver=None)
        gpus = parse_smi_csv(inventory)
        driver = next((line.strip() for line in driver_text.splitlines() if line.strip()), None)
        return _gpu_only_profile(gpus=gpus, driver=driver)


class _DefaultSmiQuery:
    def available(self) -> bool:
        return shutil.which("nvidia-smi") is not None

    def run(self, args: Sequence[str]) -> str:
        executable = shutil.which("nvidia-smi")
        if executable is None:
            raise SmiError("nvidia-smi is not available")
        completed = subprocess.run(  # noqa: S603 — argv list, not shell
            [executable, *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if completed.returncode != 0:
            raise SmiError(completed.stderr.strip() or "nvidia-smi failed")
        return completed.stdout
