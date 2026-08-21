from __future__ import annotations

import json

from breach_domain import ComponentStatus, ModelRole
from breach_models import ModelRequest, ModelResponse

MAIN_PY = '''from fastapi import FastAPI

app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
'''

INIT_PY = ""

PYPROJECT = """[project]
name = "health-api"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["fastapi"]
"""

TEST_HEALTH = '''from fastapi.testclient import TestClient

from app.main import app


def test_health() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
'''

README = """# Health API

Install dependencies, then run:

    uvicorn app.main:app --host 127.0.0.1 --port 8000

Test:

    pytest
"""

GOLDEN_FILES: dict[str, list[tuple[str, str]]] = {
    "scaffold": [
        ("app/__init__.py", INIT_PY),
        ("app/main.py", MAIN_PY),
        ("pyproject.toml", PYPROJECT),
    ],
    "tests": [
        ("tests/__init__.py", INIT_PY),
        ("tests/test_health.py", TEST_HEALTH),
    ],
    "docs": [
        ("README.md", README),
    ],
}


def _task_id_from(request: ModelRequest) -> str:
    last = request.messages[-1].content if request.messages else ""
    for line in last.splitlines():
        if line.startswith("TASK_ID="):
            return line.split("=", 1)[1].strip()
    return ""


class GoldenPathCoder:
    """CPU mock coder that emits the golden FastAPI health app as tool JSON."""

    def __init__(self) -> None:
        self.calls: list[ModelRequest] = []

    async def generate(self, request: ModelRequest) -> ModelResponse:
        self.calls.append(request)
        task_id = _task_id_from(request)
        files = GOLDEN_FILES.get(task_id, [])
        tools = [{"name": "write_file", "path": path, "content": body} for path, body in files]
        text = json.dumps({"tools": tools, "summary": f"golden {task_id or 'unknown'}"})
        return ModelResponse(
            text=text,
            model="golden-coder",
            role=ModelRole.CODER,
            finish_reason="stop",
        )

    async def health(self) -> ComponentStatus:
        return ComponentStatus.OK


class GoldenPathReviewer:
    """CPU mock reviewer. Approval is advisory; files/tests decide completion."""

    def __init__(self, *, approved: bool = True) -> None:
        self.calls: list[ModelRequest] = []
        self._approved = approved

    async def generate(self, request: ModelRequest) -> ModelResponse:
        self.calls.append(request)
        text = json.dumps({"approved": self._approved, "notes": "golden review"})
        return ModelResponse(
            text=text,
            model="golden-reviewer",
            role=ModelRole.REVIEWER,
            finish_reason="stop",
        )

    async def health(self) -> ComponentStatus:
        return ComponentStatus.OK


class ScriptedReviewer:
    """Returns a sequence of approval flags, then stays on the last value."""

    def __init__(self, approvals: list[bool]) -> None:
        self.calls: list[ModelRequest] = []
        self._approvals = list(approvals)
        self._index = 0

    async def generate(self, request: ModelRequest) -> ModelResponse:
        self.calls.append(request)
        if self._index < len(self._approvals):
            approved = self._approvals[self._index]
            self._index += 1
        else:
            approved = self._approvals[-1] if self._approvals else True
        text = json.dumps({"approved": approved, "notes": f"review {self._index}"})
        return ModelResponse(
            text=text,
            model="scripted-reviewer",
            role=ModelRole.REVIEWER,
            finish_reason="stop",
        )

    async def health(self) -> ComponentStatus:
        return ComponentStatus.OK
