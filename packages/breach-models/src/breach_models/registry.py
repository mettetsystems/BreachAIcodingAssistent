from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from breach_domain import ComponentStatus, ModelRole
from breach_models.errors import ModelRoleNotBoundError
from breach_models.mock import MockModelClient
from breach_models.protocol import ModelClient
from breach_models.schemas import ModelEndpointStatus, ModelRequest, ModelResponse

CODING_ROLES = frozenset({ModelRole.CODER, ModelRole.REVIEWER})


@dataclass(frozen=True, slots=True)
class ModelBinding:
    name: str
    role: ModelRole
    base_url: str
    model: str
    client: ModelClient


class ModelRegistry:
    """Maps logical roles to ModelClient instances. Coding roles stay direct."""

    def __init__(self, bindings: Sequence[ModelBinding]) -> None:
        self._bindings = list(bindings)
        self._by_role: dict[ModelRole, ModelBinding] = {}
        for binding in self._bindings:
            self._by_role.setdefault(binding.role, binding)

    def __bool__(self) -> bool:
        return bool(self._bindings)

    @property
    def bindings(self) -> tuple[ModelBinding, ...]:
        return tuple(self._bindings)

    def client_for(self, role: ModelRole) -> ModelClient:
        binding = self._by_role.get(role)
        if binding is None:
            raise ModelRoleNotBoundError(role.value)
        return binding.client

    def coding_client(self) -> ModelClient:
        """Local coder endpoint. Never route this through Switchyard."""
        return self.client_for(ModelRole.CODER)

    async def generate(self, role: ModelRole, request: ModelRequest) -> ModelResponse:
        return await self.client_for(role).generate(request)

    async def probe(self) -> list[ModelEndpointStatus]:
        if not self._bindings:
            return []
        return list(
            await asyncio.gather(*[self._probe_binding(binding) for binding in self._bindings])
        )

    async def summary_status(self) -> ComponentStatus:
        if not self._bindings:
            return ComponentStatus.NOT_CONFIGURED
        reports = await self.probe()
        statuses = [item.status for item in reports]
        if all(status is ComponentStatus.OK for status in statuses):
            return ComponentStatus.OK
        if any(status is ComponentStatus.UNREACHABLE for status in statuses):
            return ComponentStatus.UNREACHABLE
        return ComponentStatus.NOT_PROBED

    async def aclose(self) -> None:
        for binding in self._bindings:
            closer = getattr(binding.client, "aclose", None)
            if callable(closer):
                await closer()

    async def _probe_binding(self, binding: ModelBinding) -> ModelEndpointStatus:
        try:
            status = await binding.client.health()
            detail = None
        except Exception as exc:  # noqa: BLE001 — health must stay observational
            status = ComponentStatus.UNREACHABLE
            detail = str(exc)
        return ModelEndpointStatus(
            name=binding.name,
            role=binding.role,
            base_url=binding.base_url,
            model=binding.model,
            status=status,
            detail=detail,
        )


def registry_from_mocks(
    endpoints: Mapping[str, tuple[ModelRole, str]],
    *,
    text: str = "ok",
    status: ComponentStatus = ComponentStatus.OK,
) -> ModelRegistry:
    bindings = [
        ModelBinding(
            name=name,
            role=role,
            base_url="mock://local",
            model=model,
            client=MockModelClient(text=text, model=model, role=role, status=status),
        )
        for name, (role, model) in endpoints.items()
    ]
    return ModelRegistry(bindings)
