from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from breach_domain import JobStatus
from breach_orchestration.engine import Orchestrator
from breach_planning.protocol import PlanningRouter
from breach_planning.workflow import apply_plan
from breach_prompts.protocol import PromptRepository
from breach_storage import JobService

logger = logging.getLogger(__name__)


class OvernightQueueWorker:
    """Drains QUEUED jobs FIFO: plan if needed, then orchestrate."""

    def __init__(
        self,
        jobs: JobService,
        prompts: PromptRepository,
        planner: PlanningRouter,
        orchestrator: Orchestrator,
        *,
        max_job_concurrency: int = 1,
        poll_seconds: float = 2.0,
        after_job: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        self._jobs = jobs
        self._prompts = prompts
        self._planner = planner
        self._orchestrator = orchestrator
        self._max_jobs = max(1, max_job_concurrency)
        self._poll_seconds = poll_seconds
        self._after_job = after_job
        self._stop = asyncio.Event()
        self._task: asyncio.Task[None] | None = None
        self._in_flight: set[str] = set()

    def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._stop.clear()
        self._task = asyncio.create_task(self._loop(), name="overnight-queue-worker")

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            await self._task
            self._task = None

    async def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                await self._tick()
            except Exception:  # noqa: BLE001 — worker must keep draining
                logger.exception("overnight queue worker tick failed")
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=self._poll_seconds)
            except TimeoutError:
                continue

    async def _tick(self) -> None:
        while len(self._in_flight) < self._max_jobs:
            job = await self._jobs.claim_next()
            if job is None:
                break
            self._in_flight.add(job.job_id)
            asyncio.create_task(
                self._run_claimed(job.job_id),
                name=f"queue-job-{job.job_id}",
            )

    async def _run_claimed(self, job_id: str) -> None:
        try:
            job = await self._jobs.get(job_id)
            if job.plan is None:
                await apply_plan(self._jobs, self._prompts, self._planner, job_id)
            await self._orchestrator.run(job_id)
            await self._jobs.clear_queue_markers(job_id)
            if self._after_job is not None:
                await self._after_job(job_id)
        except Exception:  # noqa: BLE001 — isolate per-job failures
            logger.exception("overnight queue job %s failed", job_id)
            try:
                current = await self._jobs.get(job_id)
                if current.status not in {
                    JobStatus.FAILED,
                    JobStatus.CANCELLED,
                    JobStatus.COMPLETED,
                }:
                    await self._jobs.transition(
                        job_id, JobStatus.FAILED, message="overnight queue run failed"
                    )
                await self._jobs.clear_queue_markers(job_id)
            except Exception:  # noqa: BLE001
                logger.exception("failed to mark queue job %s as failed", job_id)
        finally:
            self._in_flight.discard(job_id)
