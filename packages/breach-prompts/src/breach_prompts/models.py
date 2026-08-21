from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from breach_prompts.spec import CodingPromptSpec


class PromptKind(StrEnum):
    MANUAL = "manual"
    LOCAL_ARTIFACT = "local_artifact"
    PROMPTPIPER = "promptpiper"


class PromptSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    source: PromptKind
    version: int | None = None
    abstract: str = ""
    tags: list[str] = Field(default_factory=list)


class ImportedPrompt(BaseModel):
    """Ingested prompt: structured spec plus human-readable markdown."""

    model_config = ConfigDict(extra="forbid")

    prompt_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    source: PromptKind
    spec: CodingPromptSpec
    optimized_prompt: str = ""
    version: int | None = None
    abstract: str = ""
    tags: list[str] = Field(default_factory=list)

    def summary(self) -> PromptSummary:
        return PromptSummary(
            prompt_id=self.prompt_id,
            title=self.title,
            source=self.source,
            version=self.version,
            abstract=self.abstract,
            tags=list(self.tags),
        )
