from __future__ import annotations

import os
import platform
import shutil
from pathlib import Path

from breach_domain import HardwareProfile


def _cpu_model() -> str:
    processor = platform.processor().strip()
    if processor:
        return processor
    return platform.platform()


def _ram_bytes() -> int:
    if not hasattr(os, "sysconf"):
        return 0
    try:
        pages = os.sysconf("SC_PHYS_PAGES")
        size = os.sysconf("SC_PAGE_SIZE")
    except (ValueError, OSError):
        return 0
    if isinstance(pages, int) and isinstance(size, int) and pages > 0 and size > 0:
        return pages * size
    return 0


class GenericCPUProvider:
    """Portable CPU/RAM/disk inventory. Does not call NVIDIA tools."""

    def __init__(self, *, disk_root: Path | None = None) -> None:
        self._disk_root = disk_root

    async def detect(self) -> HardwareProfile:
        root = self._disk_root if self._disk_root is not None else Path.cwd()
        if not root.exists():
            root = Path.cwd()
        usage = shutil.disk_usage(root)
        engine = "podman" if shutil.which("podman") else None
        return HardwareProfile(
            architecture=platform.machine() or "unknown",
            cpu_model=_cpu_model(),
            cpu_cores=os.cpu_count() or 1,
            ram_bytes=_ram_bytes(),
            disk_free_bytes=int(usage.free),
            gpus=[],
            driver=None,
            container_engine=engine,
        )
