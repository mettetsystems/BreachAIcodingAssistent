from __future__ import annotations

import asyncio

from breach_domain import EventType, ExecutionTask, Job, JobStatus, TaskStatus
from breach_orchestration.errors import OrchestrationNotReadyError, PlanMissingError
from breach_orchestration.graph import TaskGraph
from breach_orchestration.policy import RepairPolicy, Scheduler
from breach_orchestration.ports import (
    JobVerifier,
    MockJobVerifier,
    MockOrchestratorAdvisor,
    MockTaskExecutor,
    OrchestratorAdvisor,
    OrchestratorSnapshot,
    TaskExecutor,
    TaskOutcome,
    prefer_ready,
)
from breach_storage import JobService
from breach_workspace import WorkspaceService, provision_workspace

ORCHESTRATABLE = frozenset(
    {
        JobStatus.PLAN_CREATED,
        JobStatus.ORCHESTRATING,
        JobStatus.EXECUTING,
        JobStatus.VERIFYING,
        JobStatus.REPAIRING,
        JobStatus.PAUSED,
    }
)
RESUME_FROM = frozenset(
    {
        JobStatus.PLAN_CREATED,
        JobStatus.ORCHESTRATING,
        JobStatus.EXECUTING,
        JobStatus.VERIFYING,
        JobStatus.REPAIRING,
    }
)


class Orchestrator:
    """Authoritative workflow engine. Models advise; they do not write status."""

    def __init__(
        self,
        jobs: JobService,
        workspaces: WorkspaceService,
        *,
        scheduler: Scheduler,
        policy: RepairPolicy,
        executor: TaskExecutor | None = None,
        advisor: OrchestratorAdvisor | None = None,
        verifier: JobVerifier | None = None,
    ) -> None:
        self._jobs = jobs
        self._workspaces = workspaces
        self._scheduler = scheduler
        self._policy = policy
        self._executor = executor if executor is not None else MockTaskExecutor()
        self._advisor = advisor if advisor is not None else MockOrchestratorAdvisor()
        self._verifier = verifier if verifier is not None else MockJobVerifier()

    @property
    def executor(self) -> TaskExecutor:
        return self._executor

    async def snapshot(self, job_id: str) -> OrchestratorSnapshot:
        job = await self._jobs.get(job_id)
        if job.plan is None:
            raise PlanMissingError(job_id)
        graph = TaskGraph(job.plan)
        states = graph.initial_states() | dict(job.task_states)
        return OrchestratorSnapshot(
            job_id=job.job_id,
            status=job.status.value,
            ready_task_ids=[task.task_id for task in graph.ready(states)],
            blocked_task_ids=[task.task_id for task in graph.blocked(states)],
            task_states=states,
        )

    async def run(self, job_id: str) -> Job:
        job = await self._prepare(job_id)
        if job.status is JobStatus.COMPLETED:
            return job
        if job.plan is None:
            raise PlanMissingError(job_id)
        graph = TaskGraph(job.plan)
        states = graph.initial_states() | dict(job.task_states)
        repairs = dict(job.repair_counts)
        job = await self._jobs.set_progress(job_id, states, repairs)

        while True:
            job = await self._jobs.get(job_id)
            if job.status is JobStatus.CANCELLED:
                return job
            if job.status is JobStatus.PAUSED:
                return job
            states = graph.initial_states() | dict(job.task_states)
            repairs = dict(job.repair_counts)

            if graph.all_completed(states):
                return await self._finish(job_id, job.status)

            ready = graph.ready(states)
            advice = await self._advisor.advise(
                OrchestratorSnapshot(
                    job_id=job.job_id,
                    status=job.status.value,
                    ready_task_ids=[task.task_id for task in ready],
                    blocked_task_ids=[task.task_id for task in graph.blocked(states)],
                    task_states=states,
                )
            )
            ordered = prefer_ready(ready, advice)
            batch = self._scheduler.select(ordered, running_count=0)
            if not batch:
                if graph.has_failed(states):
                    return await self._jobs.transition(
                        job_id, JobStatus.FAILED, message="task failed and cannot repair"
                    )
                return await self._jobs.transition(
                    job_id, JobStatus.FAILED, message="orchestrator deadlock"
                )

            job = await self._jobs.get(job_id)
            if job.status is JobStatus.CANCELLED:
                return job
            if job.status is JobStatus.PAUSED:
                return job

            await self._enter_executing(job_id)
            outcomes = await self._run_batch(job_id, batch, states)
            job = await self._apply_outcomes(job_id, states, repairs, outcomes)
            if job.status is JobStatus.FAILED:
                return job
            if job.status is JobStatus.CANCELLED:
                return job
            if job.status is JobStatus.PAUSED:
                return job

    async def _prepare(self, job_id: str) -> Job:
        job = await self._jobs.get(job_id)
        if job.status is JobStatus.PAUSED:
            if job.paused_from not in RESUME_FROM:
                raise OrchestrationNotReadyError(job_id, job.status.value)
            job = await self._jobs.resume(job_id)
        if job.status is JobStatus.COMPLETED:
            return job
        if job.status not in ORCHESTRATABLE:
            raise OrchestrationNotReadyError(job_id, job.status.value)
        if job.plan is None:
            raise PlanMissingError(job_id)
        if job.status is JobStatus.PLAN_CREATED:
            await provision_workspace(self._jobs, self._workspaces, job_id)
            job = await self._jobs.transition(
                job_id, JobStatus.ORCHESTRATING, message="orchestration started"
            )
        return job

    async def _enter_executing(self, job_id: str) -> None:
        job = await self._jobs.get(job_id)
        if job.status is JobStatus.ORCHESTRATING:
            await self._jobs.transition(job_id, JobStatus.EXECUTING, message="dispatching tasks")
        elif job.status is JobStatus.REPAIRING:
            await self._jobs.transition(job_id, JobStatus.EXECUTING, message="retrying tasks")

    async def _run_batch(
        self,
        job_id: str,
        batch: list[ExecutionTask],
        states: dict[str, TaskStatus],
    ) -> list[TaskOutcome]:
        job = await self._jobs.get(job_id)
        for task in batch:
            states[task.task_id] = TaskStatus.RUNNING
            await self._jobs.record_event(
                job_id,
                EventType.TASK_STARTED,
                f"started {task.task_id}",
                task_id=task.task_id,
            )
        await self._jobs.set_progress(job_id, states, job.repair_counts)
        return list(
            await asyncio.gather(*[self._executor.execute(job, task) for task in batch])
        )

    async def _apply_outcomes(
        self,
        job_id: str,
        states: dict[str, TaskStatus],
        repairs: dict[str, int],
        outcomes: list[TaskOutcome],
    ) -> Job:
        job = await self._jobs.get(job_id)
        for outcome in outcomes:
            if outcome.passed:
                states[outcome.task_id] = TaskStatus.COMPLETED
                await self._jobs.record_event(
                    job_id,
                    EventType.TASK_COMPLETED,
                    outcome.summary,
                    task_id=outcome.task_id,
                )
                continue
            if self._policy.can_repair(outcome.task_id, repairs):
                repairs[outcome.task_id] = self._policy.next_count(outcome.task_id, repairs)
                states[outcome.task_id] = TaskStatus.REPAIRING
                if job.status is JobStatus.EXECUTING:
                    job = await self._jobs.transition(
                        job_id,
                        JobStatus.REPAIRING,
                        message=f"repair {outcome.task_id}",
                    )
                else:
                    await self._jobs.record_event(
                        job_id,
                        EventType.REPAIR_STARTED,
                        f"repair {outcome.task_id}",
                        task_id=outcome.task_id,
                    )
                continue
            states[outcome.task_id] = TaskStatus.FAILED
            await self._jobs.set_progress(job_id, states, repairs)
            return await self._jobs.transition(
                job_id,
                JobStatus.FAILED,
                message=f"task {outcome.task_id} failed after repairs",
            )
        return await self._jobs.set_progress(job_id, states, repairs)

    async def _finish(self, job_id: str, current: JobStatus) -> Job:
        if current is JobStatus.ORCHESTRATING:
            await self._jobs.transition(job_id, JobStatus.EXECUTING, message="tasks complete")
            current = JobStatus.EXECUTING
        if current is JobStatus.EXECUTING:
            await self._jobs.transition(job_id, JobStatus.VERIFYING, message="verifying")
            current = JobStatus.VERIFYING
        if current is JobStatus.REPAIRING:
            await self._jobs.transition(
                job_id, JobStatus.VERIFYING, message="verifying after repair"
            )
            current = JobStatus.VERIFYING
        job = await self._jobs.get(job_id)
        result = await self._verifier.verify(job)
        if not result.passed:
            return await self._jobs.transition(
                job_id, JobStatus.FAILED, message=result.summary
            )
        return await self._jobs.transition(job_id, JobStatus.COMPLETED, message=result.summary)
