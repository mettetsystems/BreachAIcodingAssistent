import pytest

from breach_prompts import CodingPromptSpec, CoreTaskScope, TechnicalContext


@pytest.fixture
def health_spec() -> CodingPromptSpec:
    return CodingPromptSpec(
        technical_context=TechnicalContext(environment="Python 3.12 with FastAPI"),
        core_task_scope=CoreTaskScope(
            task_type="feature",
            objective="Add GET /health for a local FastAPI service",
        ),
    )
