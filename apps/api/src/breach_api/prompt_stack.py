from __future__ import annotations

from pathlib import Path

from breach_config import AppConfig
from breach_promptpiper import PromptPiperSource
from breach_prompts import (
    CompositePromptSource,
    LocalArtifactSource,
    PromptRepository,
    PromptSource,
    RepositoryPromptSource,
)


def build_prompt_source(config: AppConfig, store: PromptRepository) -> PromptSource:
    sources: list[PromptSource] = []
    roots: list[Path] = []
    if config.promptpiper_registry_root is not None:
        roots.append(config.promptpiper_registry_root)
    if (
        config.promptpiper_artifact_root is not None
        and config.promptpiper_artifact_root not in roots
    ):
        roots.append(config.promptpiper_artifact_root)
    if roots:
        sources.append(
            LocalArtifactSource(*roots, artifacts_root=config.promptpiper_artifact_root)
        )
    if config.promptpiper_base_url:
        sources.append(PromptPiperSource(config.promptpiper_base_url))
    sources.append(RepositoryPromptSource(store))
    return CompositePromptSource(sources)
