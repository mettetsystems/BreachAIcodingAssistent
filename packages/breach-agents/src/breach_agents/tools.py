from __future__ import annotations

from typing import Any

from breach_domain import EventType, Job, Workspace
from breach_execution import ExecutionService, PatchError
from breach_storage import JobService
from breach_workspace import FileToolError, PathEscapeError, WorkspaceService

ALLOWED_TOOLS = frozenset(
    {"list_files", "read_file", "create_file", "write_file", "apply_patch"}
)


async def dispatch_tools(
    job: Job,
    workspace: Workspace,
    workspaces: WorkspaceService,
    tools: list[dict[str, Any]],
    *,
    jobs: JobService | None = None,
    execution: ExecutionService | None = None,
) -> list[str]:
    """Apply allowlisted file tools. Unknown names are ignored. No shell."""
    changed: list[str] = []
    for raw in tools:
        if not isinstance(raw, dict):
            continue
        name = str(raw.get("name", ""))
        if name not in ALLOWED_TOOLS:
            continue
        try:
            paths = await _run_one(
                job, workspace, workspaces, name, raw, execution=execution
            )
        except (FileToolError, PathEscapeError, PatchError, TypeError, ValueError):
            continue
        for path in paths:
            changed.append(path)
            if jobs is not None:
                await jobs.record_event(
                    job.job_id,
                    EventType.FILE_MODIFIED,
                    f"agent wrote {path}",
                    payload={"path": path, "tool": "agent"},
                )
    return changed


async def _run_one(
    job: Job,
    workspace: Workspace,
    workspaces: WorkspaceService,
    name: str,
    raw: dict[str, Any],
    *,
    execution: ExecutionService | None,
) -> list[str]:
    if name == "list_files":
        workspaces.list_project_files(workspace)
        return []
    path = str(raw.get("path", ""))
    if not path:
        return []
    if name == "read_file":
        workspaces.read_file(workspace, path)
        return []
    if name == "create_file":
        content = str(raw.get("content", ""))
        try:
            workspaces.create_file(workspace, path, content)
        except FileToolError:
            workspaces.write_file(workspace, path, content)
        return [path]
    if name == "write_file":
        workspaces.write_file(workspace, path, str(raw.get("content", "")))
        return [path]
    if name == "apply_patch" and execution is not None:
        diff = str(raw.get("diff", ""))
        return await execution.apply_patch(job.job_id, diff)
    return []
