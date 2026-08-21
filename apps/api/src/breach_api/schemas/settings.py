from typing import Literal

from pydantic import BaseModel, Field

from breach_domain import PlanningMode, RuntimeProfile

NetworkMode = Literal["optional", "disabled", "enabled"]


class RuntimeSettingsView(BaseModel):
    profile: RuntimeProfile
    local_only: bool
    planning_mode: PlanningMode
    max_agent_concurrency: int
    max_task_repairs: int
    coding_network: str
    testing_network: str
    dependency_download: bool
    planning_network: str


class RuntimeSettingsPatch(BaseModel):
    local_only: bool | None = None
    planning_mode: PlanningMode | None = None
    max_agent_concurrency: int | None = Field(default=None, ge=1)
    max_task_repairs: int | None = Field(default=None, ge=0)
    coding_network: NetworkMode | None = None
    testing_network: NetworkMode | None = None
    dependency_download: bool | None = None
    planning_network: NetworkMode | None = None
