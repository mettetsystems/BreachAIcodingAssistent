from typing import cast

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from breach_api.session_ops import iterate_session, write_session_handoff_for_job
from breach_domain import CodingSession, Job
from breach_prompts import ImportedPrompt
from breach_prompts.protocol import PromptRepository
from breach_reporting import read_handoff
from breach_storage import JobNotFoundError, JobService
from breach_storage.session_service import SessionNotFoundError, SessionService
from breach_workspace import WorkspaceService

router = APIRouter(prefix="/sessions", tags=["sessions"])


class IterateSessionRequest(BaseModel):
    objective: str | None = None
    title: str | None = None
    queue: bool = False
    source_job_id: str | None = None


class IterateSessionResponse(BaseModel):
    session: CodingSession
    job: Job
    prompt: ImportedPrompt


class SessionDetailResponse(BaseModel):
    session: CodingSession
    jobs: list[Job]


class HandoffResponse(BaseModel):
    session_id: str
    job_id: str
    markdown: str
    written: bool
    path: str | None = None


def _sessions(request: Request) -> SessionService:
    return cast(SessionService, request.app.state.session_service)


def _jobs(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


def _workspaces(request: Request) -> WorkspaceService:
    return cast(WorkspaceService, request.app.state.workspace_service)


def _prompts(request: Request) -> PromptRepository:
    return cast(PromptRepository, request.app.state.prompt_store)


@router.get("", response_model=list[CodingSession])
async def list_sessions(
    request: Request, include_archived: bool = False, limit: int = 50
) -> list[CodingSession]:
    return await _sessions(request).list_sessions(
        limit=max(1, min(limit, 200)), include_archived=include_archived
    )


@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session(request: Request, session_id: str) -> SessionDetailResponse:
    try:
        session = await _sessions(request).get(session_id)
        jobs = await _sessions(request).list_jobs(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return SessionDetailResponse(session=session, jobs=jobs)


@router.post("/{session_id}/archive", response_model=CodingSession)
async def archive_session(request: Request, session_id: str) -> CodingSession:
    try:
        return await _sessions(request).archive(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{session_id}/iterate", response_model=IterateSessionResponse)
async def continue_session(
    request: Request, session_id: str, body: IterateSessionRequest | None = None
) -> IterateSessionResponse:
    options = body or IterateSessionRequest()
    try:
        job, prompt = await iterate_session(
            sessions=_sessions(request),
            jobs=_jobs(request),
            workspaces=_workspaces(request),
            prompts=_prompts(request),
            session_id=session_id,
            objective=options.objective,
            title=options.title,
            queue=options.queue,
            source_job_id=options.source_job_id,
        )
        session = await _sessions(request).get(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return IterateSessionResponse(session=session, job=job, prompt=prompt)


@router.get("/{session_id}/handoff", response_model=HandoffResponse)
async def get_session_handoff(request: Request, session_id: str) -> HandoffResponse:
    try:
        session = await _sessions(request).get(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if not session.latest_job_id:
        raise HTTPException(status_code=404, detail="session has no jobs")
    job_id = session.latest_job_id
    try:
        job = await _jobs(request).get(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if job.workspace_id:
        try:
            workspace = _workspaces(request).get(job.job_id)
            layout = _workspaces(request).layout(workspace)
            existing = read_handoff(layout)
            if existing:
                return HandoffResponse(
                    session_id=session_id,
                    job_id=job_id,
                    markdown=existing,
                    written=True,
                    path=str(layout.artifacts / "SESSION_HANDOFF.md"),
                )
        except FileNotFoundError:
            pass
    updated = await write_session_handoff_for_job(
        jobs=_jobs(request),
        sessions=_sessions(request),
        workspaces=_workspaces(request),
        prompts=_prompts(request),
        job_id=job_id,
    )
    path = None
    markdown = ""
    if updated.workspace_id:
        try:
            workspace = _workspaces(request).get(updated.job_id)
            layout = _workspaces(request).layout(workspace)
            markdown = read_handoff(layout) or ""
            path = str(layout.artifacts / "SESSION_HANDOFF.md")
        except FileNotFoundError:
            markdown = ""
    return HandoffResponse(
        session_id=session_id,
        job_id=job_id,
        markdown=markdown,
        written=bool(path),
        path=path,
    )


@router.post("/{session_id}/handoff", response_model=HandoffResponse)
async def write_session_handoff_route(
    request: Request, session_id: str
) -> HandoffResponse:
    try:
        session = await _sessions(request).get(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if not session.latest_job_id:
        raise HTTPException(status_code=404, detail="session has no jobs")
    updated = await write_session_handoff_for_job(
        jobs=_jobs(request),
        sessions=_sessions(request),
        workspaces=_workspaces(request),
        prompts=_prompts(request),
        job_id=session.latest_job_id,
    )
    path = None
    markdown = ""
    if updated.workspace_id:
        try:
            workspace = _workspaces(request).get(updated.job_id)
            layout = _workspaces(request).layout(workspace)
            markdown = read_handoff(layout) or ""
            path = str(layout.artifacts / "SESSION_HANDOFF.md")
        except FileNotFoundError:
            pass
    return HandoffResponse(
        session_id=session_id,
        job_id=updated.job_id,
        markdown=markdown,
        written=bool(path),
        path=path,
    )
