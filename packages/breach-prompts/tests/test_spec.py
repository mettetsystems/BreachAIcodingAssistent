import pytest
from pydantic import ValidationError

from breach_prompts import CodingPromptSpec


def test_coding_prompt_spec_rejects_unresolved_fields(health_spec: CodingPromptSpec) -> None:
    payload = health_spec.model_dump()
    payload["unresolved_fields"] = ["core_task_scope.objective"]
    with pytest.raises(ValidationError):
        CodingPromptSpec.model_validate(payload)


def test_coding_prompt_spec_roundtrip(health_spec: CodingPromptSpec) -> None:
    restored = CodingPromptSpec.model_validate_json(health_spec.model_dump_json())
    assert restored.objective.startswith("Add GET /health")
