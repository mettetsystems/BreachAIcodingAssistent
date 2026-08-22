from typing import cast

from fastapi import APIRouter, HTTPException, Request

from breach_domain import IllegalTransitionError, Job
from breach_storage import (
    JobNotEnqueueableError,
    JobNotFoundError,
    JobNotQueuedError,
    JobService,
)

router = APIRouter(tags=["queue"])


def _service(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


def _not_found(exc: JobNotFoundError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@router.get("/queue", response_model=list[Job])
async def list_queue(request: Request) -> list[Job]:
    return await _service(request).list_queue()


@router.post("/jobs/{job_id}/queue", response_model=Job)
async def enqueue_job(request: Request, job_id: str) -> Job:
    try:
        return await _service(request).enqueue(job_id)
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    except (JobNotEnqueueableError, IllegalTransitionError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.delete("/jobs/{job_id}/queue", response_model=Job)
async def dequeue_job(request: Request, job_id: str) -> Job:
    try:
        return await _service(request).remove_from_queue(job_id)
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    except (JobNotQueuedError, IllegalTransitionError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
