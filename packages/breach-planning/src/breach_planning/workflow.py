from __future__ import annotations

from breach_domain import Job, JobStatus
from breach_planning.errors import (
    PlanningError,
    PlanningNotReadyError,
    PlanningValidationError,
    PromptMissingError,
)
from breach_planning.protocol import PlanningRouter
from breach_planning.schemas import PlanningRequest, PlanningResult
from breach_prompts.protocol import PromptRepository
from breach_storage import JobService


async def apply_plan(
    jobs: JobService,
    prompts: PromptRepository,
    router: PlanningRouter,
    job_id: str,
) -> tuple[Job, PlanningResult]:
    """PROMPT_IMPORTED/VALIDATED → PLANNING → validated plan → PLAN_CREATED.

    Models do not write job status. Failures transition to FAILED.
    """
    job = await jobs.get(job_id)
    if job.status is JobStatus.PROMPT_IMPORTED:
        await _require_prompt_content(job, prompts)
        job = await jobs.transition(job_id, JobStatus.VALIDATED, message="prompt validated")
    if job.status is not JobStatus.VALIDATED:
        raise PlanningNotReadyError(job_id, job.status.value)
    if job.prompt_id is None:
        raise PromptMissingError(job_id)
    imported = await prompts.get(job.prompt_id)
    if imported is None:
        raise PromptMissingError(job_id)
    objective = imported.spec.objective.strip() or imported.title
    request = PlanningRequest(
        job_id=job.job_id,
        title=job.title,
        objective=objective,
        spec=imported.spec,
        optimized_prompt=imported.optimized_prompt,
    )
    job = await jobs.transition(job_id, JobStatus.PLANNING, message="planning started")
    try:
        result = await router.create_plan(request)
        await jobs.set_plan(job_id, result.plan)
        job = await jobs.transition(
            job_id,
            JobStatus.PLAN_CREATED,
            message=f"plan created via {result.route.value}",
        )
        return job, result
    except Exception as exc:
        await jobs.transition(job_id, JobStatus.FAILED, message=str(exc)[:500])
        if isinstance(exc, PlanningError):
            raise
        raise PlanningError("planning failed") from exc


async def _require_prompt_content(job: Job, prompts: PromptRepository) -> None:
    if job.prompt_id is None:
        raise PromptMissingError(job.job_id)
    imported = await prompts.get(job.prompt_id)
    if imported is None:
        raise PromptMissingError(job.job_id)
    if not imported.spec.objective.strip() and not imported.optimized_prompt.strip():
        raise PlanningValidationError("imported prompt has empty objective and body")
