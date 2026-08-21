from typing import cast

from fastapi import APIRouter, HTTPException, Request

from breach_api.schemas.reports import JobReportResponse
from breach_config import AppConfig
from breach_domain import Job
from breach_prompts.protocol import PromptRepository
from breach_reporting import (
    JobReportInput,
    assemble_report_input,
    render_markdown,
    write_report_artifacts,
)
from breach_storage import JobNotFoundError, JobService
from breach_workspace import WorkspaceService

router = APIRouter(prefix="/jobs", tags=["reports"])


def _jobs(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


def _workspaces(request: Request) -> WorkspaceService:
    return cast(WorkspaceService, request.app.state.workspace_service)


def _config(request: Request) -> AppConfig:
    return cast(AppConfig, request.app.state.config)


def _prompts(request: Request) -> PromptRepository:
    return cast(PromptRepository, request.app.state.prompt_store)


async def _original_request(request: Request, job: Job) -> str:
    if job.prompt_id is None:
        return ""
    stored = await _prompts(request).get(job.prompt_id)
    if stored is None:
        return ""
    return stored.optimized_prompt


def _models_used(config: AppConfig) -> list[str]:
    return [f"{name}:{endpoint.model}" for name, endpoint in config.models.items()]


async def _assemble(request: Request, job: Job) -> JobReportInput:
    events = await _jobs(request).list_events(job.job_id)
    files: list[str] = []
    test_summary: str | None = None
    if job.workspace_id:
        try:
            workspace = _workspaces(request).get(job.job_id)
            files = _workspaces(request).list_project_files(workspace)
            result_path = _workspaces(request).layout(workspace).artifacts / "test_result.json"
            if result_path.is_file():
                test_summary = result_path.read_text(encoding="utf-8")[:2000]
        except FileNotFoundError:
            files = []
    return assemble_report_input(
        job,
        events=events,
        files=files,
        models_used=_models_used(_config(request)),
        planning_route=_config(request).planning_mode.value,
        original_request=await _original_request(request, job),
        test_summary=test_summary,
    )


@router.get("/{job_id}/report", response_model=JobReportResponse)
async def get_or_create_report(request: Request, job_id: str) -> JobReportResponse:
    try:
        job = await _jobs(request).get(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    assembled = await _assemble(request, job)
    markdown = render_markdown(assembled)
    written = False
    report_path = None
    manifest_path = None
    if job.workspace_id:
        try:
            workspace = _workspaces(request).get(job.job_id)
            layout = _workspaces(request).layout(workspace)
            paths = write_report_artifacts(layout, markdown, assembled)
            written = True
            report_path = str(paths["report"])
            manifest_path = str(paths["manifest"])
        except FileNotFoundError:
            written = False
    return JobReportResponse(
        job_id=job.job_id,
        markdown=markdown,
        written=written,
        report_path=report_path,
        manifest_path=manifest_path,
        repairs=assembled.repairs,
    )
