from breach_domain.enums import JobStatus

ALLOWED_TRANSITIONS: dict[JobStatus, frozenset[JobStatus]] = {
    JobStatus.CREATED: frozenset(
        {JobStatus.PROMPT_IMPORTED, JobStatus.CANCELLED, JobStatus.FAILED}
    ),
    JobStatus.PROMPT_IMPORTED: frozenset(
        {
            JobStatus.VALIDATED,
            JobStatus.QUEUED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.VALIDATED: frozenset(
        {
            JobStatus.PLANNING,
            JobStatus.QUEUED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.QUEUED: frozenset(
        {
            JobStatus.VALIDATED,
            JobStatus.PLAN_CREATED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.PLANNING: frozenset(
        {
            JobStatus.PLAN_CREATED,
            JobStatus.PAUSED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.PLAN_CREATED: frozenset(
        {
            JobStatus.ORCHESTRATING,
            JobStatus.QUEUED,
            JobStatus.PAUSED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.ORCHESTRATING: frozenset(
        {
            JobStatus.EXECUTING,
            JobStatus.PAUSED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.EXECUTING: frozenset(
        {
            JobStatus.VERIFYING,
            JobStatus.REPAIRING,
            JobStatus.PAUSED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.VERIFYING: frozenset(
        {
            JobStatus.COMPLETED,
            JobStatus.REPAIRING,
            JobStatus.PAUSED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.REPAIRING: frozenset(
        {
            JobStatus.EXECUTING,
            JobStatus.VERIFYING,
            JobStatus.PAUSED,
            JobStatus.CANCELLED,
            JobStatus.FAILED,
        }
    ),
    JobStatus.PAUSED: frozenset(
        {
            JobStatus.PLANNING,
            JobStatus.PLAN_CREATED,
            JobStatus.ORCHESTRATING,
            JobStatus.EXECUTING,
            JobStatus.VERIFYING,
            JobStatus.REPAIRING,
            JobStatus.QUEUED,
            JobStatus.CANCELLED,
        }
    ),
    JobStatus.COMPLETED: frozenset(),
    JobStatus.FAILED: frozenset(),
    JobStatus.CANCELLED: frozenset(),
}

GOLDEN_PATH: tuple[JobStatus, ...] = (
    JobStatus.CREATED,
    JobStatus.PROMPT_IMPORTED,
    JobStatus.VALIDATED,
    JobStatus.PLANNING,
    JobStatus.PLAN_CREATED,
    JobStatus.ORCHESTRATING,
    JobStatus.EXECUTING,
    JobStatus.VERIFYING,
    JobStatus.COMPLETED,
)


class IllegalTransitionError(ValueError):
    def __init__(self, current: JobStatus, target: JobStatus) -> None:
        self.current = current
        self.target = target
        super().__init__(f"Illegal job transition: {current} -> {target}")


class JobStateMachine:
    """Deterministic job status transitions. Models may not mutate state."""

    @staticmethod
    def allowed_targets(current: JobStatus) -> frozenset[JobStatus]:
        return ALLOWED_TRANSITIONS[current]

    @staticmethod
    def can_transition(current: JobStatus, target: JobStatus) -> bool:
        return target in ALLOWED_TRANSITIONS[current]

    @staticmethod
    def transition(current: JobStatus, target: JobStatus) -> JobStatus:
        if target not in ALLOWED_TRANSITIONS[current]:
            raise IllegalTransitionError(current, target)
        return target

    @staticmethod
    def is_terminal(status: JobStatus) -> bool:
        return not ALLOWED_TRANSITIONS[status]
