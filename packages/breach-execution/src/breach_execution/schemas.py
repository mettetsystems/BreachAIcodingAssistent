from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CommandPurpose = Literal["coding", "testing"]


class CommandRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    argv: list[str] = Field(min_length=1)
    timeout_seconds: float = Field(default=30, gt=0, le=600)
    purpose: CommandPurpose = "coding"


class CommandResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    argv: list[str]
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False
    duration_ms: int = Field(ge=0)
    denied: bool = False


class TestResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    exit_code: int
    summary: str
    stdout: str
    stderr: str
    timed_out: bool = False
    duration_ms: int = Field(ge=0)
