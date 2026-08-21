from __future__ import annotations

from breach_domain import HardwareProfile
from breach_hardware.protocol import HardwareProvider
from breach_hardware.runtime import ContainerRuntime


class CompositeHardwareProvider:
    """CPU inventory plus optional GPU and container-engine probes."""

    def __init__(
        self,
        cpu: HardwareProvider,
        gpu: HardwareProvider | None = None,
        runtime: ContainerRuntime | None = None,
    ) -> None:
        self._cpu = cpu
        self._gpu = gpu
        self._runtime = runtime

    async def detect(self) -> HardwareProfile:
        base = await self._cpu.detect()
        gpus = list(base.gpus)
        driver = base.driver
        if self._gpu is not None:
            extra = await self._gpu.detect()
            if extra.gpus:
                gpus = list(extra.gpus)
            if extra.driver:
                driver = extra.driver
        engine = base.container_engine
        if self._runtime is not None:
            info = await self._runtime.inspect()
            engine = info.engine if info.available else None
        return base.model_copy(update={"gpus": gpus, "driver": driver, "container_engine": engine})
