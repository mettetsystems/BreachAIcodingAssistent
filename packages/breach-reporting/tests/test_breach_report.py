from datetime import UTC, datetime
from pathlib import Path

from breach_domain import (
    AuditEvent,
    EventType,
    ExecutionPlan,
    ExecutionTask,
    Job,
    JobStatus,
    RiskLevel,
    TaskStatus,
)
from breach_reporting import assemble_report_input, render_markdown, write_report_artifacts
from breach_workspace.paths import layout_for


def _job() -> Job:
    now = datetime.now(UTC)
    return Job(
        job_id="job-1",
        title="Health API",
        status=JobStatus.COMPLETED,
        created_at=now,
        updated_at=now,
        plan=ExecutionPlan(
            plan_version="1",
            summary="Health API",
            architecture_decisions=["FastAPI"],
            tasks=[
                ExecutionTask(
                    task_id="scaffold",
                    title="Scaffold",
                    objective="Create app",
                    relevant_files=[],
                    expected_files=["app/main.py"],
                    acceptance_criteria=["health"],
                    suggested_tests=["pytest"],
                    risk_level=RiskLevel.LOW,
                    parallelizable=True,
                )
            ],
            final_validation=["pytest"],
        ),
        task_states={"scaffold": TaskStatus.COMPLETED},
        repair_counts={"scaffold": 1},
    )


def test_report_contains_required_sections_without_hidden_reasoning() -> None:
    now = datetime.now(UTC)
    events = [
        AuditEvent(
            event_id="evt-1",
            event_type=EventType.FILE_MODIFIED,
            timestamp=now,
            message="wrote app/main.py",
            job_id="job-1",
            payload={"path": "app/main.py"},
        ),
        AuditEvent(
            event_id="evt-2",
            event_type=EventType.TEST_COMPLETED,
            timestamp=now,
            message="pytest passed",
            job_id="job-1",
            payload={"summary": "1 passed"},
        ),
    ]
    report = assemble_report_input(
        _job(),
        events=events,
        files=["app/main.py", "README.md"],
        models_used=["mock-coder"],
        planning_route="LOCAL",
        original_request="Build a FastAPI health app",
        test_summary="1 passed",
    )
    markdown = render_markdown(report)
    for heading in (
        "Original Request",
        "Planning Route",
        "Models Used",
        "Architecture Implemented",
        "Tasks Completed",
        "Files Created",
        "Files Modified",
        "Tests Executed",
        "Test Results",
        "Repairs Performed",
        "Known Limitations",
        "Manual Next Steps",
    ):
        assert heading in markdown
    assert "chain of thought" not in markdown.lower()
    assert "Build a FastAPI health app" in markdown
    assert report.repairs == 1
    assert "app/main.py" in report.files_modified


def test_write_report_stays_in_artifacts(tmp_path: Path) -> None:
    layout = layout_for(tmp_path / "job-1")
    report = assemble_report_input(
        _job(),
        events=[],
        files=["README.md"],
        models_used=[],
        planning_route="LOCAL",
    )
    markdown = render_markdown(report)
    paths = write_report_artifacts(layout, markdown, report)
    assert paths["report"].is_relative_to(layout.artifacts)
    assert paths["manifest"].name == "run_manifest.json"
    assert "Health API" in paths["report"].read_text(encoding="utf-8")
