from __future__ import annotations

from breach_domain import AuditEvent, EventType, Job, TaskStatus
from breach_reporting.schemas import JobReportInput


def _event_paths(events: list[AuditEvent], event_type: EventType) -> list[str]:
    paths: list[str] = []
    seen: set[str] = set()
    for event in events:
        if event.event_type is not event_type:
            continue
        path = str(event.payload.get("path") or event.payload.get("relative_path") or "")
        if path and path not in seen:
            seen.add(path)
            paths.append(path)
    return paths


def assemble_report_input(
    job: Job,
    *,
    events: list[AuditEvent],
    files: list[str],
    models_used: list[str],
    planning_route: str,
    original_request: str = "",
    test_summary: str | None = None,
) -> JobReportInput:
    completed = [
        task.task_id
        for task in (job.plan.tasks if job.plan is not None else [])
        if job.task_states.get(task.task_id) is TaskStatus.COMPLETED
    ]
    if not completed and job.plan is not None:
        completed = [
            task_id
            for task_id, status in job.task_states.items()
            if status is TaskStatus.COMPLETED
        ]
    tests = [
        event.message
        for event in events
        if event.event_type in {EventType.TEST_STARTED, EventType.TEST_COMPLETED}
    ]
    last_test = next(
        (event for event in reversed(events) if event.event_type is EventType.TEST_COMPLETED),
        None,
    )
    results = test_summary or (
        str(last_test.payload.get("summary") or last_test.message) if last_test else "not run"
    )
    architecture = list(job.plan.architecture_decisions) if job.plan is not None else []
    limitations = [
        "Report contains observable actions only.",
        "The human reviews generated code before any Git operations.",
    ]
    next_steps = [
        "Review the project workspace locally.",
        "The human performs Git and GitHub operations if desired.",
    ]
    return JobReportInput(
        job_id=job.job_id,
        title=job.title,
        status=job.status.value,
        original_request=original_request.strip(),
        planning_route=planning_route,
        models_used=models_used,
        architecture=architecture,
        tasks_completed=completed,
        files_created=list(files),
        files_modified=_event_paths(events, EventType.FILE_MODIFIED),
        tests_executed=tests,
        test_results=results,
        repairs=sum(job.repair_counts.values()),
        limitations=limitations,
        next_steps=next_steps,
    )


def render_markdown(report: JobReportInput) -> str:
    def bullets(items: list[str], empty: str = "None.") -> str:
        if not items:
            return empty
        return "\n".join(f"- {item}" for item in items)

    request = report.original_request or "(not recorded)"
    models = bullets(report.models_used, "None configured.")
    return f"""# BREACH_REPORT

Job `{report.job_id}` — {report.title}

Status: **{report.status}**

## Original Request

{request}

## Planning Route

{report.planning_route}

## Models Used

{models}

## Architecture Implemented

{bullets(report.architecture)}

## Tasks Completed

{bullets(report.tasks_completed)}

## Files Created

{bullets(report.files_created)}

## Files Modified

{bullets(report.files_modified)}

## Tests Executed

{bullets(report.tests_executed)}

## Test Results

{report.test_results}

## Repairs Performed

{report.repairs}

## Known Limitations

{bullets(report.limitations)}

## Manual Next Steps

{bullets(report.next_steps)}
"""
