from __future__ import annotations

from breach_domain import ComponentStatus, ModelRole
from breach_models.schemas import ModelRequest, ModelResponse


class MockModelClient:
    """Deterministic ModelClient for CPU tests. Does not call a model server."""

    def __init__(
        self,
        *,
        text: str = "ok",
        model: str = "mock",
        role: ModelRole | None = None,
        status: ComponentStatus = ComponentStatus.OK,
    ) -> None:
        self._text = text
        self._model = model
        self._role = role
        self._status = status
        self.calls: list[ModelRequest] = []

    async def generate(self, request: ModelRequest) -> ModelResponse:
        self.calls.append(request)
        last = request.messages[-1].content
        text = self._text if self._text != "echo" else last
        return ModelResponse(
            text=text,
            model=self._model,
            role=self._role,
            finish_reason="stop",
            usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
        )

    async def health(self) -> ComponentStatus:
        return self._status
