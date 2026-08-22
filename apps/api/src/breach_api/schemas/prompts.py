from pydantic import BaseModel, Field

from breach_domain import Job
from breach_prompts import CodingPromptSpec, ImportedPrompt


class ManualPromptRequest(BaseModel):
    title: str = Field(min_length=1)
    optimized_prompt: str = ""
    spec: CodingPromptSpec | None = None
    prompt_id: str | None = None
    abstract: str = ""
    tags: list[str] = Field(default_factory=list)


class ImportPromptRequest(BaseModel):
    prompt_id: str = Field(min_length=1)


class StartedJobResponse(BaseModel):
    job: Job
    prompt: ImportedPrompt


class StartJobRequest(BaseModel):
    queue: bool = False
