from pathlib import Path

from breach_agents import assemble_context
from breach_domain import ExecutionTask, RiskLevel, Workspace
from breach_workspace import WorkspaceService


def test_context_includes_task_and_repo(tmp_path: Path) -> None:
    workspaces = WorkspaceService(tmp_path / "jobs")
    created = workspaces.create("job-1")
    workspaces.write_file(created, "app/main.py", "def health():\n    return 1\n")
    workspace = Workspace(workspace_id="job-1", job_id="job-1", root=created.root)
    packed = assemble_context(
        workspaces,
        workspace,
        ExecutionTask(
            task_id="tests",
            title="Tests",
            objective="prove health",
            relevant_files=["app/main.py"],
            expected_files=["tests/test_health.py"],
            risk_level=RiskLevel.LOW,
            parallelizable=True,
        ),
        char_budget=4_000,
    )
    assert "TASK_ID=tests" in packed
    assert "app/main.py" in packed
    assert "health" in packed
