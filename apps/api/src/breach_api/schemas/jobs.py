from pydantic import BaseModel, Field

from breach_domain import JobStatus


class CreateJobRequest(BaseModel):
    title: str = Field(min_length=1)


class TransitionJobRequest(BaseModel):
    target: JobStatus
    message: str | None = None
