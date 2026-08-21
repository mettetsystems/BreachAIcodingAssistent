from typing import cast

from fastapi import APIRouter, HTTPException, Query, Request

from breach_api.schemas.workspace import (
    RepoContextResponse,
    SearchRequest,
    SearchResponse,
    SnapshotRequest,
    WorkspaceFileContent,
    WorkspaceView,
    WriteWorkspaceFileRequest,
)
from breach_context import FilesystemTextSearcher, RepoMapper
from breach_domain import EventType, Workspace
from breach_storage import JobNotFoundError, JobService
from breach_workspace import (
    FileToolError,
    PathEscapeError,
    WorkspaceMissingError,
    WorkspaceNotReadyError,
    WorkspaceService,
    provision_workspace,
    require_workspace,
)

router = APIRouter(prefix="/jobs", tags=["workspace"])


def _jobs(request: Request) -> JobService:
    return cast(JobService, request.app.state.job_service)


def _workspaces(request: Request) -> WorkspaceService:
    return cast(WorkspaceService, request.app.state.workspace_service)


def _view(service: WorkspaceService, workspace: Workspace) -> WorkspaceView:
    layout = service.layout(workspace)
    return WorkspaceView(
        workspace_id=workspace.workspace_id,
        job_id=workspace.job_id,
        root=str(layout.root),
        project=str(layout.project),
        files=service.list_project_files(workspace),
        snapshots=service.list_snapshots(workspace),
    )


@router.post("/{job_id}/workspace", response_model=WorkspaceView)
async def create_workspace(request: Request, job_id: str) -> WorkspaceView:
    try:
        await provision_workspace(_jobs(request), _workspaces(request), job_id)
        _job, workspace = await require_workspace(
            _jobs(request), _workspaces(request), job_id
        )
        return _view(_workspaces(request), workspace)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceNotReadyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except PathEscapeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{job_id}/workspace", response_model=WorkspaceView)
async def get_workspace(request: Request, job_id: str) -> WorkspaceView:
    try:
        _job, workspace = await require_workspace(
            _jobs(request), _workspaces(request), job_id
        )
        return _view(_workspaces(request), workspace)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{job_id}/workspace/files", response_model=WorkspaceFileContent)
async def read_workspace_file(
    request: Request,
    job_id: str,
    path: str = Query(min_length=1),
) -> WorkspaceFileContent:
    try:
        _job, workspace = await require_workspace(
            _jobs(request), _workspaces(request), job_id
        )
        content = _workspaces(request).read_file(workspace, path)
        return WorkspaceFileContent(path=path, content=content)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PathEscapeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileToolError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{job_id}/workspace/files", response_model=WorkspaceView)
async def write_workspace_file(
    request: Request, job_id: str, body: WriteWorkspaceFileRequest
) -> WorkspaceView:
    try:
        _job, workspace = await require_workspace(
            _jobs(request), _workspaces(request), job_id
        )
        _workspaces(request).write_file(workspace, body.path, body.content)
        await _jobs(request).record_event(
            job_id,
            EventType.FILE_MODIFIED,
            f"wrote {body.path}",
            payload={"path": body.path},
        )
        return _view(_workspaces(request), workspace)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PathEscapeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileToolError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{job_id}/workspace/snapshots", response_model=WorkspaceView)
async def snapshot_workspace(
    request: Request, job_id: str, body: SnapshotRequest | None = None
) -> WorkspaceView:
    payload = body or SnapshotRequest()
    try:
        _job, workspace = await require_workspace(
            _jobs(request), _workspaces(request), job_id
        )
        destination = _workspaces(request).snapshot(workspace, payload.name)
        await _jobs(request).record_event(
            job_id,
            EventType.SNAPSHOT_CREATED,
            f"snapshot {destination.name}",
            payload={"snapshot": destination.name},
        )
        return _view(_workspaces(request), workspace)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PathEscapeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileToolError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{job_id}/context", response_model=RepoContextResponse)
async def job_context(request: Request, job_id: str) -> RepoContextResponse:
    try:
        _job, workspace = await require_workspace(
            _jobs(request), _workspaces(request), job_id
        )
        project = _workspaces(request).layout(workspace).project
        mapper = RepoMapper()
        return RepoContextResponse(
            files=mapper.map(project),
            symbols=mapper.python_symbols(project),
        )
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{job_id}/context/search", response_model=SearchResponse)
async def search_job_context(
    request: Request, job_id: str, body: SearchRequest
) -> SearchResponse:
    try:
        _job, workspace = await require_workspace(
            _jobs(request), _workspaces(request), job_id
        )
        project = _workspaces(request).layout(workspace).project
        hits = FilesystemTextSearcher().search(project, body.pattern, limit=body.limit)
        return SearchResponse(hits=hits)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
