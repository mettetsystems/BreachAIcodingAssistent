from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

REPORT_FILENAME = "BREACH_REPORT.md"
MANIFEST_FILENAME = "run_manifest.json"


class JobReportInput(BaseModel):
    """Observable facts only. Do not include hidden reasoning."""

    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    status: str = Field(min_length=1)
    original_request: str = ""
    planning_route: str = "LOCAL"
    models_used: list[str] = Field(default_factory=list)
    architecture: list[str] = Field(default_factory=list)
    tasks_completed: list[str] = Field(default_factory=list)
    files_created: list[str] = Field(default_factory=list)
    files_modified: list[str] = Field(default_factory=list)
    tests_executed: list[str] = Field(default_factory=list)
    test_results: str = "not run"
    repairs: int = Field(default=0, ge=0)
    limitations: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
