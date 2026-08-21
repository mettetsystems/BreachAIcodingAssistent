import pytest

from breach_prompts import (
    CodingPromptSpec,
    CompositePromptSource,
    ManualPromptSource,
    PromptNotFoundError,
)


@pytest.mark.asyncio
async def test_composite_prefers_first_source(health_spec: CodingPromptSpec) -> None:
    first = ManualPromptSource()
    second = ManualPromptSource()
    await first.add(
        "From first",
        optimized_prompt="one",
        spec=health_spec,
        prompt_id="shared",
    )
    await second.add(
        "From second",
        optimized_prompt="two",
        spec=health_spec,
        prompt_id="shared",
    )
    await second.add(
        "Only second",
        optimized_prompt="only",
        spec=health_spec,
        prompt_id="other",
    )
    source = CompositePromptSource([first, second])
    listed = await source.list_prompts()
    ids = [item.prompt_id for item in listed]
    assert ids == ["shared", "other"]
    loaded = await source.get_prompt("shared")
    assert loaded.title == "From first"


@pytest.mark.asyncio
async def test_composite_missing() -> None:
    source = CompositePromptSource([ManualPromptSource()])
    with pytest.raises(PromptNotFoundError):
        await source.get_prompt("missing")
