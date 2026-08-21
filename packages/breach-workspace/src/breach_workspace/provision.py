from __future__ import annotations

from breach_domain import Job, JobStatus, Workspace
from breach_storage import JobService
from breach_workspace.errors import WorkspaceMissingError, WorkspaceNotReadyError
from breach_workspace.service import WorkspaceService

READY_STATUSES = frozenset(
    {
        JobStatus.PLAN_CREATED,
        JobStatus.ORCHESTRATING,
        JobStatus.EXECUTING,
        JobStatus.VERIFYING,
        JobStatus.REPAIRING,
        JobStatus.PAUSED,
    }
)


async def provision_workspace(
    jobs: JobService,
    workspaces: WorkspaceService,
    job_id: str,
) -> Job:
    job = await jobs.get(job_id)
    if job.status not in READY_STATUSES:
        raise WorkspaceNotReadyError(job_id, job.status.value)
    if job.workspace_id:
        workspaces.get(job.job_id)
        return job
    workspace = workspaces.create(job.job_id)
    return await jobs.set_workspace(job_id, workspace.workspace_id)


async def require_workspace(
    jobs: JobService,
    workspaces: WorkspaceService,
    job_id: str,
) -> tuple[Job, Workspace]:
    job = await jobs.get(job_id)
    if job.workspace_id is None:
        raise WorkspaceMissingError(job_id)
    return job, workspaces.get(job.job_id)
