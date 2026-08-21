import pytest

from breach_prompts import CodingPromptSpec, ManualPromptSource, PromptKind, PromptNotFoundError


@pytest.mark.asyncio
async def test_manual_source_add_list_get(health_spec: CodingPromptSpec) -> None:
    source = ManualPromptSource()
    prompt = await source.add(
        "Health API",
        optimized_prompt="# Health API\nReturn ok.",
        spec=health_spec,
        prompt_id="manual-health",
    )
    assert prompt.source is PromptKind.MANUAL
    listed = await source.list_prompts()
    assert listed[0].prompt_id == "manual-health"
    loaded = await source.get_prompt("manual-health")
    assert "Return ok" in loaded.optimized_prompt


@pytest.mark.asyncio
async def test_manual_source_missing() -> None:
    source = ManualPromptSource()
    with pytest.raises(PromptNotFoundError):
        await source.get_prompt("missing")
