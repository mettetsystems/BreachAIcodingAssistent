from breach_domain import AuditEvent, Job, JobStatus, RuntimeConfiguration


class MemoryJobRepository:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}

    async def get(self, job_id: str) -> Job | None:
        job = self._jobs.get(job_id)
        return job.model_copy(deep=True) if job is not None else None

    async def save(self, job: Job) -> None:
        self._jobs[job.job_id] = job.model_copy(deep=True)

    async def list_jobs(self, *, limit: int = 50) -> list[Job]:
        ordered = sorted(
            self._jobs.values(), key=lambda job: job.updated_at, reverse=True
        )
        return [job.model_copy(deep=True) for job in ordered[:limit]]

    async def list_by_statuses(self, statuses: frozenset[JobStatus]) -> list[Job]:
        return [
            job.model_copy(deep=True)
            for job in self._jobs.values()
            if job.status in statuses
        ]


class MemoryEventRepository:
    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    async def append(self, event: AuditEvent) -> None:
        self._events.append(event.model_copy(deep=True))

    async def list_for_job(self, job_id: str) -> list[AuditEvent]:
        return [
            event.model_copy(deep=True)
            for event in self._events
            if event.job_id == job_id
        ]

    async def list_recent(self, *, limit: int = 100) -> list[AuditEvent]:
        return [event.model_copy(deep=True) for event in self._events[-limit:]]


class MemoryConfigurationRepository:
    def __init__(self) -> None:
        self._values: dict[str, str] = {}
        self._runtime: RuntimeConfiguration | None = None

    async def get(self, key: str) -> str | None:
        return self._values.get(key)

    async def set(self, key: str, value: str) -> None:
        self._values[key] = value

    async def load_runtime(self) -> RuntimeConfiguration | None:
        return self._runtime.model_copy() if self._runtime is not None else None

    async def save_runtime(self, config: RuntimeConfiguration) -> None:
        self._runtime = config.model_copy()


class MemoryStorageHealth:
    async def ping(self) -> bool:
        return True
