from typing import cast

from fastapi import APIRouter, Request

from breach_api.schemas.hardware import HardwareReport
from breach_config import AppConfig
from breach_hardware import (
    ContainerRuntime,
    HardwareProvider,
    recommend_agent_concurrency,
    suggest_profile,
)

router = APIRouter(prefix="/hardware", tags=["hardware"])


def _config(request: Request) -> AppConfig:
    return cast(AppConfig, request.app.state.config)


def _hardware(request: Request) -> HardwareProvider:
    return cast(HardwareProvider, request.app.state.hardware_provider)


def _runtime(request: Request) -> ContainerRuntime:
    return cast(ContainerRuntime, request.app.state.container_runtime)


@router.get("", response_model=HardwareReport)
async def hardware_report(request: Request) -> HardwareReport:
    config = _config(request)
    hardware = await _hardware(request).detect()
    runtime = await _runtime(request).inspect()
    engine = runtime.engine if runtime.available else hardware.container_engine
    return HardwareReport(
        architecture=hardware.architecture,
        cpu_model=hardware.cpu_model,
        cpu_cores=hardware.cpu_cores,
        ram_bytes=hardware.ram_bytes,
        disk_free_bytes=hardware.disk_free_bytes,
        gpus=hardware.gpus,
        driver=hardware.driver,
        container_engine=engine,
        container_available=runtime.available,
        container_version=runtime.version,
        configured_profile=config.profile,
        suggested_profile=suggest_profile(hardware),
        gpu_role_mapping=config.gpu_role_mapping,
        configured_concurrency=config.max_agent_concurrency,
        recommended_concurrency=recommend_agent_concurrency(
            hardware,
            config.max_agent_concurrency,
        ),
    )
