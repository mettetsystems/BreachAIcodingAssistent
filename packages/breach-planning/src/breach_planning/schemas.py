from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from breach_domain import ExecutionPlan
from breach_prompts import CodingPromptSpec


class PlanningRoute(StrEnum):
    MOCK = "mock"
    LOCAL = "local"
    SWITCHYARD_LOCAL = "switchyard_local"
    SWITCHYARD_FOUNDATION = "switchyard_foundation"


class PlanningRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    objective: str = Field(min_length=1)
    spec: CodingPromptSpec
    optimized_prompt: str = ""


class PlanningResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan: ExecutionPlan
    route: PlanningRoute
    classifier_reason: str | None = None


class ClassifierDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route: Literal["local", "foundation"]
    reason: str = ""
