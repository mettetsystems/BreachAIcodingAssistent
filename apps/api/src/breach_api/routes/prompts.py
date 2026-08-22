from typing import cast

from fastapi import APIRouter, HTTPException, Request

from breach_api.schemas.prompts import ManualPromptRequest, StartedJobResponse, StartJobRequest
from breach_prompts import (
    ImportedPrompt,
    PromptNotFoundError,
    PromptSource,
    PromptSourceError,
    PromptSummary,
    PromptValidationError,
    new_manual_prompt_id,
    spec_from_objective,
)
from breach_prompts.protocol import PromptRepository
from breach_storage import JobService
from breach_storage.session_service import SessionService

router = APIRouter(prefix="/prompts", tags=["prompts"])


def _source(request: Request) -> PromptSource:
    return cast(PromptSource, request.app.state.prompt_source)


def _store(request: Request) -> PromptRepository:
    return cast(PromptRepository, request.app.state.prompt_store)


def _jobs(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


def _sessions(request: Request) -> SessionService:
    return cast(SessionService, request.app.state.session_service)


def _not_found(exc: PromptNotFoundError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@router.get("", response_model=list[PromptSummary])
async def list_prompts(request: Request) -> list[PromptSummary]:
    try:
        return await _source(request).list_prompts()
    except PromptSourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/manual", response_model=ImportedPrompt)
async def create_manual_prompt(
    request: Request, body: ManualPromptRequest
) -> ImportedPrompt:
    prompt = ImportedPrompt(
        prompt_id=body.prompt_id or new_manual_prompt_id(),
        title=body.title,
        source="manual",
        spec=body.spec or spec_from_objective(body.title),
        optimized_prompt=body.optimized_prompt,
        abstract=body.abstract,
        tags=list(body.tags),
    )
    await _store(request).save(prompt)
    return prompt


@router.get("/{prompt_id}", response_model=ImportedPrompt)
async def get_prompt(request: Request, prompt_id: str) -> ImportedPrompt:
    try:
        return await _source(request).get_prompt(prompt_id)
    except PromptNotFoundError as exc:
        raise _not_found(exc) from exc
    except PromptValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PromptSourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/{prompt_id}/jobs", response_model=StartedJobResponse)
async def start_job_from_prompt(
    request: Request,
    prompt_id: str,
    body: StartJobRequest | None = None,
) -> StartedJobResponse:
    options = body or StartJobRequest()
    try:
        imported = await _source(request).get_prompt(prompt_id)
    except PromptNotFoundError as exc:
        raise _not_found(exc) from exc
    except PromptValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PromptSourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    await _store(request).save(imported)
    job = await _jobs(request).create_job(imported.title)
    job = await _jobs(request).import_prompt(job.job_id, imported.prompt_id)
    _, job = await _sessions(request).ensure_for_job(job)
    if options.queue:
        job = await _jobs(request).enqueue(job.job_id)
    return StartedJobResponse(job=job, prompt=imported)
