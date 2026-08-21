from pathlib import Path

import pytest

from breach_hardware.cpu import GenericCPUProvider


@pytest.mark.asyncio
async def test_cpu_provider_reads_host_without_gpu_tools(tmp_path: Path) -> None:
    (tmp_path / "marker").write_text("ok", encoding="utf-8")
    profile = await GenericCPUProvider(disk_root=tmp_path).detect()
    assert profile.cpu_cores >= 1
    assert profile.architecture
    assert profile.cpu_model
    assert profile.disk_free_bytes >= 0
    assert profile.gpus == []
    assert profile.driver is None
