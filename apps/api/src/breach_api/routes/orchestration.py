from typing import cast

from fastapi import APIRouter, HTTPException, Request

from breach_api.schemas.orchestration import OrchestrationView
from breach_domain import IllegalTransitionError
from breach_orchestration import (
    OrchestrationNotReadyError,
    Orchestrator,
    PlanMissingError,
)
from breach_storage import JobNotFoundError, JobNotPausedError, JobService

router = APIRouter(prefix="/jobs", tags=["orchestration"])


def _orchestrator(request: Request) -> Orchestrator:
    return cast(Orchestrator, request.app.state.orchestrator)


def _jobs(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


@router.post("/{job_id}/orchestrate", response_model=OrchestrationView)
async def orchestrate_job(request: Request, job_id: str) -> OrchestrationView:
    engine = _orchestrator(request)
    try:
        job = await engine.run(job_id)
        snapshot = await engine.snapshot(job_id)
        return OrchestrationView.from_snapshot(snapshot, job.repair_counts)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PlanMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (
        OrchestrationNotReadyError,
        JobNotPausedError,
        IllegalTransitionError,
    ) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{job_id}/orchestration", response_model=OrchestrationView)
async def get_orchestration(request: Request, job_id: str) -> OrchestrationView:
    try:
        job = await _jobs(request).get(job_id)
        snapshot = await _orchestrator(request).snapshot(job_id)
        return OrchestrationView.from_snapshot(snapshot, job.repair_counts)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PlanMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
