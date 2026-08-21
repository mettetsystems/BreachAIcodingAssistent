from __future__ import annotations

from typing import Protocol

from breach_domain import ComponentStatus
from breach_models.schemas import ModelRequest, ModelResponse


class ModelClient(Protocol):
    async def generate(self, request: ModelRequest) -> ModelResponse: ...

    async def health(self) -> ComponentStatus: ...
