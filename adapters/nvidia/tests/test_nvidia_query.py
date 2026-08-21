from collections.abc import Sequence

import pytest

from breach_nvidia import NvidiaHardwareProvider, SmiError, parse_smi_csv


class ScriptedSmi:
    def __init__(
        self,
        *,
        available: bool = True,
        outputs: dict[tuple[str, ...], str] | None = None,
    ) -> None:
        self._available = available
        self._outputs = outputs or {}
        self.calls: list[tuple[str, ...]] = []

    def available(self) -> bool:
        return self._available

    def run(self, args: Sequence[str]) -> str:
        key = tuple(args)
        self.calls.append(key)
        if key not in self._outputs:
            raise SmiError("unexpected nvidia-smi arguments")
        return self._outputs[key]


def test_parse_smi_csv_reads_index_name_and_vram() -> None:
    text = "0, NVIDIA GeForce RTX 2070 Super, 8192\n1, NVIDIA GeForce RTX 5090, 32607\n"
    devices = parse_smi_csv(text)
    assert devices[0].name == "NVIDIA GeForce RTX 2070 Super"
    assert devices[0].index == 0
    assert devices[0].vram_mib == 8192
    assert devices[1].name == "NVIDIA GeForce RTX 5090"


@pytest.mark.asyncio
async def test_missing_nvidia_smi_returns_empty_inventory() -> None:
    profile = await NvidiaHardwareProvider(ScriptedSmi(available=False)).detect()
    assert profile.gpus == []
    assert profile.driver is None


@pytest.mark.asyncio
async def test_nvidia_smi_failure_does_not_raise() -> None:
    query = ScriptedSmi(available=True, outputs={})
    profile = await NvidiaHardwareProvider(query).detect()
    assert profile.gpus == []


@pytest.mark.asyncio
async def test_nvidia_smi_inventory_is_configuration_input_not_logic() -> None:
    query = ScriptedSmi(
        available=True,
        outputs={
            (
                "--query-gpu=index,name,memory.total",
                "--format=csv,noheader,nounits",
            ): "0, RTX 2070 Super, 8192\n1, RTX 5090, 32607\n",
            ("--query-gpu=driver_version", "--format=csv,noheader"): "575.00\n575.00\n",
        },
    )
    profile = await NvidiaHardwareProvider(query).detect()
    assert [gpu.name for gpu in profile.gpus] == ["RTX 2070 Super", "RTX 5090"]
    assert profile.driver == "575.00"
