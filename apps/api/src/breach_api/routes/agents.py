from typing import Any, cast

from fastapi import APIRouter, HTTPException, Request

from breach_domain import AgentAssignment
from breach_orchestration import Orchestrator
from breach_storage import JobNotFoundError, JobService

router = APIRouter(prefix="/jobs", tags=["agents"])


def _jobs(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


def _orchestrator(request: Request) -> Orchestrator:
    return cast(Orchestrator, request.app.state.orchestrator)


@router.get("/{job_id}/agents", response_model=list[AgentAssignment])
async def list_job_agents(request: Request, job_id: str) -> list[AgentAssignment]:
    try:
        await _jobs(request).get(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    executor: Any = _orchestrator(request).executor
    assignments = list(getattr(executor, "assignments", []))
    return [item for item in assignments if item.job_id == job_id]
