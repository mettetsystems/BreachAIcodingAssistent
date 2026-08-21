from datetime import UTC, datetime

from breach_agents import AgentPool, GoldenPathCoder
from breach_domain import ExecutionTask, Job, RiskLevel


def test_pool_sessions_share_one_coder() -> None:
    coder = GoldenPathCoder()
    pool = AgentPool(coder, token_budget=128)
    now = datetime.now(UTC)
    job = Job(job_id="job-1", title="Health API", created_at=now, updated_at=now)
    task = ExecutionTask(
        task_id="scaffold",
        title="Scaffold",
        objective="app",
        risk_level=RiskLevel.LOW,
        parallelizable=False,
    )
    first = pool.open(job, task)
    second = pool.open(job, task)
    assert first.coder is second.coder is coder
    assert first.assignment.agent_id != second.assignment.agent_id
