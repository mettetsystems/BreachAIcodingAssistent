from pathlib import Path

import pytest

from breach_prompts import (
    CodingPromptSpec,
    LocalArtifactSource,
    PromptKind,
    PromptNotFoundError,
)


def _write_prompt(folder: Path, *, prompt_id: str, title: str, spec: CodingPromptSpec) -> None:
    folder.mkdir(parents=True)
    (folder / "coding_prompt_spec.json").write_text(spec.model_dump_json(), encoding="utf-8")
    (folder / "optimized_prompt.md").write_text("# Health API\n", encoding="utf-8")
    (folder / "metadata.yaml").write_text(
        f"prompt_id: {prompt_id}\nversion: 1\ntitle: {title}\nabstract: local\ntags: []\n",
        encoding="utf-8",
    )


@pytest.mark.asyncio
async def test_local_artifact_reads_spec_and_markdown(
    tmp_path: Path, health_spec: CodingPromptSpec
) -> None:
    registry = tmp_path / "registry"
    prompt_dir = registry / "health-api-abcd1234"
    _write_prompt(prompt_dir, prompt_id="health-api-abcd1234", title="Health API", spec=health_spec)
    source = LocalArtifactSource(registry)
    listed = await source.list_prompts()
    assert listed[0].prompt_id == "health-api-abcd1234"
    assert listed[0].source is PromptKind.LOCAL_ARTIFACT
    loaded = await source.get_prompt("health-api-abcd1234")
    assert loaded.spec.objective.startswith("Add GET /health")
    assert loaded.optimized_prompt.startswith("# Health API")


@pytest.mark.asyncio
async def test_local_artifact_rejects_path_escape(
    tmp_path: Path, health_spec: CodingPromptSpec
) -> None:
    registry = tmp_path / "registry"
    _write_prompt(
        registry / "health-api-abcd1234",
        prompt_id="health-api-abcd1234",
        title="Health API",
        spec=health_spec,
    )
    source = LocalArtifactSource(registry)
    with pytest.raises(PromptNotFoundError):
        await source.get_prompt("../secret")
