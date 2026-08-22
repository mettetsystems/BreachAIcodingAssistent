import pytest

from breach_domain import GOLDEN_PATH, IllegalTransitionError, JobStateMachine, JobStatus


def test_golden_path_transitions_are_legal() -> None:
    for current, target in zip(GOLDEN_PATH, GOLDEN_PATH[1:], strict=False):
        assert JobStateMachine.can_transition(current, target)
        assert JobStateMachine.transition(current, target) is target


def test_models_cannot_skip_to_completed() -> None:
    assert not JobStateMachine.can_transition(JobStatus.CREATED, JobStatus.COMPLETED)
    with pytest.raises(IllegalTransitionError):
        JobStateMachine.transition(JobStatus.CREATED, JobStatus.COMPLETED)


def test_terminal_states_have_no_exits() -> None:
    for status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
        assert JobStateMachine.is_terminal(status)
        assert JobStateMachine.allowed_targets(status) == frozenset()


def test_pause_and_resume() -> None:
    assert JobStateMachine.can_transition(JobStatus.PLANNING, JobStatus.PAUSED)
    assert JobStateMachine.can_transition(JobStatus.EXECUTING, JobStatus.PAUSED)
    assert JobStateMachine.can_transition(JobStatus.PAUSED, JobStatus.EXECUTING)
    assert JobStateMachine.can_transition(JobStatus.PAUSED, JobStatus.PLANNING)
    assert not JobStateMachine.can_transition(JobStatus.PAUSED, JobStatus.COMPLETED)


def test_repair_loop_is_bounded_by_workflow_not_state() -> None:
    assert JobStateMachine.can_transition(JobStatus.VERIFYING, JobStatus.REPAIRING)
    assert JobStateMachine.can_transition(JobStatus.REPAIRING, JobStatus.EXECUTING)
    assert JobStateMachine.can_transition(JobStatus.REPAIRING, JobStatus.VERIFYING)


def test_queue_transitions_for_overnight_runs() -> None:
    assert JobStateMachine.can_transition(JobStatus.PROMPT_IMPORTED, JobStatus.QUEUED)
    assert JobStateMachine.can_transition(JobStatus.VALIDATED, JobStatus.QUEUED)
    assert JobStateMachine.can_transition(JobStatus.PLAN_CREATED, JobStatus.QUEUED)
    assert JobStateMachine.can_transition(JobStatus.QUEUED, JobStatus.VALIDATED)
    assert JobStateMachine.can_transition(JobStatus.QUEUED, JobStatus.PLAN_CREATED)
    assert JobStateMachine.can_transition(JobStatus.PAUSED, JobStatus.QUEUED)
