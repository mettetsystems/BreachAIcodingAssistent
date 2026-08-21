from pathlib import Path

import pytest

from breach_domain import GpuDevice, HardwareProfile, RuntimeProfile
from breach_hardware import (
    CompositeHardwareProvider,
    MockContainerRuntime,
    MockHardwareProvider,
    PrivilegedContainersForbidden,
    recommend_agent_concurrency,
    suggest_profile,
)
from breach_hardware.mock import default_mock_profile


def _gpu_profile(*names: str) -> HardwareProfile:
    profile = default_mock_profile()
    return profile.model_copy(
        update={
            "gpus": [GpuDevice(name=name, index=index) for index, name in enumerate(names)],
        }
    )


@pytest.mark.asyncio
async def test_mock_hardware_is_deterministic() -> None:
    provider = MockHardwareProvider()
    first = await provider.detect()
    second = await provider.detect()
    assert first == second
    assert first.gpus == []
    assert first.cpu_cores == 8


def test_suggest_profile_follows_gpu_count() -> None:
    assert suggest_profile(default_mock_profile()) is RuntimeProfile.CPU
    assert suggest_profile(_gpu_profile("RTX 5090")) is RuntimeProfile.SINGLE_GPU
    assert suggest_profile(_gpu_profile("RTX 2070 Super", "RTX 5090")) is RuntimeProfile.DUAL_NVIDIA


def test_recommend_concurrency_never_exceeds_configured() -> None:
    cpu = default_mock_profile()
    gpus = _gpu_profile("RTX 5090", "RTX 2070 Super")
    assert recommend_agent_concurrency(cpu, 4) == 2
    assert recommend_agent_concurrency(gpus, 2) == 2
    assert recommend_agent_concurrency(gpus, 1) == 1


def test_recommend_concurrency_rejects_invalid_limit() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        recommend_agent_concurrency(default_mock_profile(), 0)


@pytest.mark.asyncio
async def test_composite_merges_gpu_inventory_without_raising_limits() -> None:
    cpu = MockHardwareProvider()
    gpu = MockHardwareProvider(_gpu_profile("RTX 5090"))
    runtime = MockContainerRuntime(available=True, version="5.0.0")
    detected = await CompositeHardwareProvider(cpu, gpu, runtime).detect()
    assert detected.cpu_model == "mock-cpu"
    assert detected.gpus[0].name == "RTX 5090"
    assert detected.container_engine == "podman"
    assert recommend_agent_concurrency(detected, 2) == 2


def test_mock_runtime_rejects_privileged() -> None:
    runtime = MockContainerRuntime(available=True)
    with pytest.raises(PrivilegedContainersForbidden):
        runtime.compose_argv(Path("compose.yaml"), ["up", "--privileged"])
