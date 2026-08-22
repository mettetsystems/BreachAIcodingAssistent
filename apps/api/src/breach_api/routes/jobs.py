import asyncio
import json
from collections.abc import AsyncIterator
from typing import cast

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from breach_api.schemas.jobs import CreateJobRequest, TransitionJobRequest
from breach_api.schemas.prompts import ImportPromptRequest
from breach_domain import AuditEvent, IllegalTransitionError, Job, JobStatus
from breach_planning import (
    PlanningError,
    PlanningEscalationDenied,
    PlanningNotReadyError,
    PlanningRouter,
    PlanningValidationError,
    PromptMissingError,
    apply_plan,
)
from breach_prompts import (
    ImportedPrompt,
    PromptNotFoundError,
    PromptSource,
    PromptSourceError,
    PromptValidationError,
)
from breach_prompts.protocol import PromptRepository
from breach_storage import JobNotFoundError, JobNotPausedError, JobService

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _service(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


def _source(request: Request) -> PromptSource:
    return cast(PromptSource, request.app.state.prompt_source)


def _store(request: Request) -> PromptRepository:
    return cast(PromptRepository, request.app.state.prompt_store)


def _planner(request: Request) -> PlanningRouter:
    return cast(PlanningRouter, request.app.state.planning_router)


def _not_found(exc: JobNotFoundError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@router.post("", response_model=Job)
async def create_job(request: Request, body: CreateJobRequest) -> Job:
    job = await _service(request).create_job(body.title)
    sessions = getattr(request.app.state, "session_service", None)
    if sessions is not None:
        _, job = await sessions.ensure_for_job(job)
    return job


@router.get("", response_model=list[Job])
async def list_jobs(request: Request) -> list[Job]:
    return await _service(request).list_jobs()


@router.get("/{job_id}", response_model=Job)
async def get_job(request: Request, job_id: str) -> Job:
    try:
        return await _service(request).get(job_id)
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc


@router.get("/{job_id}/events", response_model=list[AuditEvent])
async def list_job_events(request: Request, job_id: str) -> list[AuditEvent]:
    try:
        return await _service(request).list_events(job_id)
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc


@router.get("/{job_id}/events/stream")
async def stream_job_events(
    request: Request, job_id: str, once: bool = False
) -> StreamingResponse:
    try:
        await _service(request).get(job_id)
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc

    async def generate() -> AsyncIterator[str]:
        seen: set[str] = set()
        while True:
            if await request.is_disconnected():
                break
            events = await _service(request).list_events(job_id)
            for event in events:
                if event.event_id in seen:
                    continue
                seen.add(event.event_id)
                payload = json.dumps(event.model_dump(mode="json"))
                yield f"id: {event.event_id}\ndata: {payload}\n\n"
            if once:
                break
            await asyncio.sleep(0.5)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{job_id}/pause", response_model=Job)
async def pause_job(request: Request, job_id: str) -> Job:
    try:
        return await _service(request).transition(
            job_id, JobStatus.PAUSED, message="paused by operator"
        )
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    except IllegalTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{job_id}/cancel", response_model=Job)
async def cancel_job(request: Request, job_id: str) -> Job:
    try:
        return await _service(request).transition(
            job_id, JobStatus.CANCELLED, message="cancelled by operator"
        )
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    except IllegalTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{job_id}/transition", response_model=Job)
async def transition_job(
    request: Request, job_id: str, body: TransitionJobRequest
) -> Job:
    try:
        return await _service(request).transition(
            job_id, body.target, message=body.message
        )
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    except IllegalTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{job_id}/resume", response_model=Job)
async def resume_job(request: Request, job_id: str) -> Job:
    try:
        return await _service(request).resume(job_id)
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    except (JobNotPausedError, IllegalTransitionError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{job_id}/import", response_model=Job)
async def import_prompt_into_job(
    request: Request, job_id: str, body: ImportPromptRequest
) -> Job:
    try:
        imported = await _source(request).get_prompt(body.prompt_id)
        await _store(request).save(imported)
        return await _service(request).import_prompt(job_id, imported.prompt_id)
    except PromptNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    except IllegalTransitionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except PromptValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PromptSourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/{job_id}/plan", response_model=Job)
async def plan_job(request: Request, job_id: str) -> Job:
    try:
        job, _result = await apply_plan(
            _service(request),
            _store(request),
            _planner(request),
            job_id,
        )
        return job
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    except PromptMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (
        PlanningNotReadyError,
        PlanningEscalationDenied,
        IllegalTransitionError,
    ) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except PlanningValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PlanningError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/{job_id}/prompt", response_model=ImportedPrompt)
async def get_job_prompt(request: Request, job_id: str) -> ImportedPrompt:
    try:
        job = await _service(request).get(job_id)
    except JobNotFoundError as exc:
        raise _not_found(exc) from exc
    if job.prompt_id is None:
        raise HTTPException(status_code=404, detail="job has no imported prompt")
    stored = await _store(request).get(job.prompt_id)
    if stored is not None:
        return stored
    try:
        return await _source(request).get_prompt(job.prompt_id)
    except PromptNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PromptSourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
