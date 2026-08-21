import pytest
from pydantic import ValidationError

from breach_domain import ComponentStatus, ModelRole
from breach_models import ChatMessage, MockModelClient, ModelRequest


@pytest.mark.asyncio
async def test_mock_generate_is_deterministic() -> None:
    client = MockModelClient(text="planned", model="mock-planner", role=ModelRole.PLANNER)
    request = ModelRequest(messages=[ChatMessage(role="user", content="plan a health API")])
    response = await client.generate(request)
    assert response.text == "planned"
    assert response.model == "mock-planner"
    assert response.role is ModelRole.PLANNER
    assert await client.health() is ComponentStatus.OK
    assert client.calls[0].messages[0].content.startswith("plan")


@pytest.mark.asyncio
async def test_mock_echo_mode() -> None:
    client = MockModelClient(text="echo")
    response = await client.generate(
        ModelRequest(messages=[ChatMessage(role="user", content="hello")])
    )
    assert response.text == "hello"


def test_request_rejects_empty_messages() -> None:
    with pytest.raises(ValidationError):
        ModelRequest(messages=[])
