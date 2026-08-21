from breach_config import AppConfig, PathProvider
from breach_hardware import (
    CompositeHardwareProvider,
    ContainerRuntime,
    GenericCPUProvider,
    HardwareProvider,
)
from breach_nvidia import NvidiaHardwareProvider
from breach_podman import PodmanRuntime


def build_hardware_stack(
    config: AppConfig,
    path_provider: PathProvider,
    hardware_provider: HardwareProvider | None = None,
    container_runtime: ContainerRuntime | None = None,
) -> tuple[HardwareProvider, ContainerRuntime]:
    runtime = container_runtime if container_runtime is not None else PodmanRuntime()
    if hardware_provider is not None:
        return hardware_provider, runtime
    provider = CompositeHardwareProvider(
        GenericCPUProvider(disk_root=config.resolved_data_root(path_provider)),
        NvidiaHardwareProvider(),
        runtime,
    )
    return provider, runtime
