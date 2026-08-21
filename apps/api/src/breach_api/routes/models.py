from typing import cast

from fastapi import APIRouter, Request

from breach_api.schemas.models import ModelsIndexResponse
from breach_config import AppConfig
from breach_models import ModelRegistry

router = APIRouter(prefix="/models", tags=["models"])


def _registry(request: Request) -> ModelRegistry:
    return cast(ModelRegistry, request.app.state.model_registry)


def _config(request: Request) -> AppConfig:
    return cast(AppConfig, request.app.state.config)


@router.get("", response_model=ModelsIndexResponse)
async def list_models(request: Request) -> ModelsIndexResponse:
    endpoints = await _registry(request).probe()
    return ModelsIndexResponse(
        endpoints=endpoints,
        gpu_role_mapping=_config(request).gpu_role_mapping,
    )
