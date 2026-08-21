from pydantic import BaseModel, ConfigDict, Field

from breach_execution import CommandResult, TestResult


class RunCommandRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    argv: list[str] = Field(min_length=1)
    timeout_seconds: float = Field(default=30, gt=0, le=600)
    purpose: str = "coding"


class RunTestsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timeout_seconds: float = Field(default=60, gt=0, le=600)


class ApplyPatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diff: str = Field(min_length=1)


class PatchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    changed: list[str]


class CommandResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result: CommandResult


class TestResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result: TestResult
