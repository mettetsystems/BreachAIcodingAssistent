from __future__ import annotations

from breach_domain import ComponentStatus, HardwareProfile, RuntimeProfile


def suggest_profile(hardware: HardwareProfile) -> RuntimeProfile:
    if len(hardware.gpus) >= 2:
        return RuntimeProfile.DUAL_NVIDIA
    if len(hardware.gpus) == 1:
        return RuntimeProfile.SINGLE_GPU
    return RuntimeProfile.CPU


def recommend_agent_concurrency(hardware: HardwareProfile, configured: int) -> int:
    if configured < 1:
        raise ValueError("configured concurrency must be at least 1")
    if not hardware.gpus:
        return min(configured, 2)
    return configured


def gpu_component_status(hardware: HardwareProfile) -> ComponentStatus:
    if hardware.gpus:
        return ComponentStatus.OK
    return ComponentStatus.NOT_CONFIGURED


def runtime_component_status(*, available: bool) -> ComponentStatus:
    if available:
        return ComponentStatus.OK
    return ComponentStatus.NOT_CONFIGURED
