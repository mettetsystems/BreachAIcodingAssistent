from typing import cast

from fastapi import APIRouter, Request

from breach_api.schemas.health import (
    API_VERSION,
    SERVICE_NAME,
    HealthResponse,
    SystemHealthResponse,
    utc_now,
)
from breach_config import AppConfig, PathProvider
from breach_domain import ComponentStatus
from breach_hardware import (
    ContainerRuntime,
    HardwareProvider,
    gpu_component_status,
    runtime_component_status,
    suggest_profile,
)
from breach_models import ModelRegistry
from breach_storage import JobService
from breach_switchyard import SwitchyardClient

router = APIRouter(tags=["health"])


def _config(request: Request) -> AppConfig:
    return cast(AppConfig, request.app.state.config)


def _path_provider(request: Request) -> PathProvider:
    return cast(PathProvider, request.app.state.path_provider)


def _job_service(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


def _model_registry(request: Request) -> ModelRegistry:
    return cast(ModelRegistry, request.app.state.model_registry)


def _switchyard_client(request: Request) -> SwitchyardClient | None:
    return getattr(request.app.state, "switchyard_client", None)


def _hardware(request: Request) -> HardwareProvider:
    return cast(HardwareProvider, request.app.state.hardware_provider)


def _runtime(request: Request) -> ContainerRuntime:
    return cast(ContainerRuntime, request.app.state.container_runtime)


def _promptpiper_status(config: AppConfig) -> ComponentStatus:
    if config.promptpiper_base_url:
        return ComponentStatus.NOT_PROBED
    roots = [
        path
        for path in (config.promptpiper_registry_root, config.promptpiper_artifact_root)
        if path is not None
    ]
    if not roots:
        return ComponentStatus.NOT_CONFIGURED
    if any(path.is_dir() for path in roots):
        return ComponentStatus.OK
    return ComponentStatus.UNREACHABLE


def _optional_url_status(url: str | None) -> ComponentStatus:
    if not url:
        return ComponentStatus.NOT_CONFIGURED
    return ComponentStatus.NOT_PROBED


async def _switchyard_status(request: Request, config: AppConfig) -> ComponentStatus:
    client = _switchyard_client(request)
    if client is not None:
        return await client.health()
    return _optional_url_status(config.switchyard_base_url)


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    config = _config(request)
    return HealthResponse(
        status="ok",
        service=SERVICE_NAME,
        version=API_VERSION,
        timestamp=utc_now(),
        profile=config.profile,
        local_only=config.local_only,
    )


@router.get("/health/system", response_model=SystemHealthResponse)
async def system_health(request: Request) -> SystemHealthResponse:
    config = _config(request)
    provider = _path_provider(request)
    storage_ok = await _job_service(request).ping()
    models = await _model_registry(request).summary_status()
    hardware = await _hardware(request).detect()
    runtime = await _runtime(request).inspect()
    return SystemHealthResponse(
        api="ok",
        storage=ComponentStatus.OK if storage_ok else ComponentStatus.UNREACHABLE,
        models=models,
        gpu=gpu_component_status(hardware),
        container_runtime=runtime_component_status(available=runtime.available),
        promptpiper=_promptpiper_status(config),
        switchyard=await _switchyard_status(request, config),
        suggested_profile=suggest_profile(hardware),
        data_root=str(config.resolved_data_root(provider)),
        profile=config.profile,
        local_only=config.local_only,
        coding_network=config.network.coding_network,
        testing_network=config.network.testing_network,
        dependency_download=config.network.dependency_download,
    )
