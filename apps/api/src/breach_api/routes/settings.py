from typing import cast

from fastapi import APIRouter, Request

from breach_api.schemas.settings import RuntimeSettingsPatch, RuntimeSettingsView
from breach_config import AppConfig, NetworkPolicySettings
from breach_storage import ConfigurationRepository

router = APIRouter(prefix="/config", tags=["settings"])


def _config(request: Request) -> AppConfig:
    return cast(AppConfig, request.app.state.config)


def _view(config: AppConfig) -> RuntimeSettingsView:
    return RuntimeSettingsView(
        profile=config.profile,
        local_only=config.local_only,
        planning_mode=config.planning_mode,
        max_agent_concurrency=config.max_agent_concurrency,
        max_task_repairs=config.max_task_repairs,
        coding_network=config.network.coding_network,
        testing_network=config.network.testing_network,
        dependency_download=config.network.dependency_download,
        planning_network=config.network.planning_network,
    )


def _apply_patch(config: AppConfig, body: RuntimeSettingsPatch) -> AppConfig:
    updates: dict[str, object] = {}
    if body.local_only is not None:
        updates["local_only"] = body.local_only
    if body.planning_mode is not None:
        updates["planning_mode"] = body.planning_mode
    if body.max_agent_concurrency is not None:
        updates["max_agent_concurrency"] = body.max_agent_concurrency
    if body.max_task_repairs is not None:
        updates["max_task_repairs"] = body.max_task_repairs
    network = config.network.model_copy()
    if body.coding_network is not None:
        network = network.model_copy(update={"coding_network": body.coding_network})
    if body.testing_network is not None:
        network = network.model_copy(update={"testing_network": body.testing_network})
    if body.dependency_download is not None:
        network = network.model_copy(update={"dependency_download": body.dependency_download})
    if body.planning_network is not None:
        network = network.model_copy(update={"planning_network": body.planning_network})
    local_only = body.local_only if body.local_only is not None else config.local_only
    if local_only:
        network = NetworkPolicySettings(
            planning_network=network.planning_network,
            coding_network="disabled",
            testing_network="disabled",
            dependency_download=False,
        )
    updates["network"] = network
    return config.model_copy(update=updates)


@router.get("", response_model=RuntimeSettingsView)
def get_settings(request: Request) -> RuntimeSettingsView:
    return _view(_config(request))


@router.patch("", response_model=RuntimeSettingsView)
async def patch_settings(request: Request, body: RuntimeSettingsPatch) -> RuntimeSettingsView:
    updated = _apply_patch(_config(request), body)
    request.app.state.config = updated
    configuration = cast(
        ConfigurationRepository | None,
        getattr(request.app.state, "configuration", None),
    )
    if configuration is not None:
        await configuration.save_runtime(updated.to_runtime_configuration())
    return _view(updated)
