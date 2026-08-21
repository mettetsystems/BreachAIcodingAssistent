from __future__ import annotations

from breach_config import AppConfig
from breach_models import ModelBinding, ModelRegistry
from breach_openai_compatible import OpenAICompatibleClient


def build_model_registry(config: AppConfig) -> ModelRegistry:
    bindings = [
        ModelBinding(
            name=name,
            role=endpoint.role,
            base_url=endpoint.base_url,
            model=endpoint.model,
            client=OpenAICompatibleClient(
                endpoint.base_url,
                endpoint.model,
                role=endpoint.role,
            ),
        )
        for name, endpoint in config.models.items()
    ]
    return ModelRegistry(bindings)
