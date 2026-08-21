import pytest

from breach_domain import ComponentStatus, ModelRole
from breach_models import (
    ChatMessage,
    MockModelClient,
    ModelBinding,
    ModelRegistry,
    ModelRequest,
    ModelRoleNotBoundError,
    registry_from_mocks,
)


@pytest.mark.asyncio
async def test_registry_routes_by_role() -> None:
    registry = registry_from_mocks(
        {
            "planner": (ModelRole.PLANNER, "mock-planner"),
            "coder": (ModelRole.CODER, "mock-coder"),
        },
        text="ok",
    )
    coder = registry.coding_client()
    response = await coder.generate(
        ModelRequest(messages=[ChatMessage(role="user", content="write health")])
    )
    assert response.model == "mock-coder"
    assert response.role is ModelRole.CODER
    report = await registry.probe()
    assert {item.role for item in report} == {ModelRole.PLANNER, ModelRole.CODER}
    assert await registry.summary_status() is ComponentStatus.OK


@pytest.mark.asyncio
async def test_registry_missing_role() -> None:
    registry = ModelRegistry([])
    with pytest.raises(ModelRoleNotBoundError):
        registry.client_for(ModelRole.CODER)
    assert await registry.summary_status() is ComponentStatus.NOT_CONFIGURED


@pytest.mark.asyncio
async def test_registry_unreachable_summary() -> None:
    registry = ModelRegistry(
        [
            ModelBinding(
                name="coder",
                role=ModelRole.CODER,
                base_url="mock://local",
                model="mock-coder",
                client=MockModelClient(status=ComponentStatus.UNREACHABLE),
            )
        ]
    )
    assert await registry.summary_status() is ComponentStatus.UNREACHABLE
