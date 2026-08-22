from __future__ import annotations

from breach_domain import EventType, Job, JobStatus
from breach_prompts import ImportedPrompt, PromptKind, new_manual_prompt_id, spec_from_objective
from breach_prompts.protocol import PromptRepository
from breach_reporting import (
    build_working_notes,
    read_handoff,
    render_session_handoff,
    write_handoff_artifact,
)
from breach_storage import JobService
from breach_storage.session_service import SessionService
from breach_workspace import WorkspaceService


def build_iteration_prompt(
    *,
    title: str,
    handoff_markdown: str | None,
    objective: str | None,
) -> str:
    parts: list[str] = [
        f"# Continue session: {title}",
        "",
        "Import the prior iteration handoff and codebase. Improve or extend the existing project.",
    ]
    if objective and objective.strip():
        parts.extend(["", "## New Objective", "", objective.strip()])
    if handoff_markdown and handoff_markdown.strip():
        parts.extend(["", "## Prior Session Handoff", "", handoff_markdown.strip()])
    else:
        parts.extend(
            [
                "",
                "## Prior Session Handoff",
                "",
                "(No SESSION_HANDOFF.md was found on the previous iteration.)",
            ]
        )
    return "\n".join(parts)


async def write_session_handoff_for_job(
    *,
    jobs: JobService,
    sessions: SessionService,
    workspaces: WorkspaceService,
    prompts: PromptRepository,
    job_id: str,
) -> Job:
    job = await jobs.get(job_id)
    session, job = await sessions.ensure_for_job(job)
    if not job.workspace_id:
        return job
    try:
        workspace = workspaces.get(job.job_id)
    except FileNotFoundError:
        return job
    layout = workspaces.layout(workspace)
    files = workspaces.list_project_files(workspace)
    events = await jobs.list_events(job.job_id)
    original = ""
    if job.prompt_id:
        stored = await prompts.get(job.prompt_id)
        if stored is not None:
            original = stored.optimized_prompt
    architecture = list(job.plan.architecture_decisions) if job.plan else []
    task_titles = [task.title for task in job.plan.tasks] if job.plan else []
    plan_summary = job.plan.summary if job.plan else ""
    event_messages = [event.message for event in events[-40:]]
    test_summary = ""
    test_path = layout.artifacts / "test_result.json"
    if test_path.is_file():
        test_summary = test_path.read_text(encoding="utf-8")[:500]
    notes = build_working_notes(
        plan_summary=plan_summary,
        architecture=architecture,
        task_titles=task_titles,
        event_messages=event_messages,
        test_summary=test_summary,
    )
    markdown = render_session_handoff(
        session_id=session.session_id,
        job_id=job.job_id,
        title=job.title,
        iteration=job.iteration,
        initial_prompt=original,
        working_notes=notes,
        files=files,
    )
    path = write_handoff_artifact(layout, markdown)
    await sessions.record_job(job)
    await jobs.record_event(
        job.job_id,
        EventType.HANDOFF_WRITTEN,
        f"wrote {path.name}",
        payload={
            "session_id": session.session_id,
            "path": str(path),
            "iteration": job.iteration,
            "status": job.status.value,
        },
    )
    return job


async def write_handoff_if_complete(
    *,
    jobs: JobService,
    sessions: SessionService,
    workspaces: WorkspaceService,
    prompts: PromptRepository,
    job_id: str,
) -> Job | None:
    job = await jobs.get(job_id)
    if job.status is not JobStatus.COMPLETED:
        return None
    return await write_session_handoff_for_job(
        jobs=jobs,
        sessions=sessions,
        workspaces=workspaces,
        prompts=prompts,
        job_id=job_id,
    )


async def iterate_session(
    *,
    sessions: SessionService,
    jobs: JobService,
    workspaces: WorkspaceService,
    prompts: PromptRepository,
    session_id: str,
    objective: str | None = None,
    title: str | None = None,
    queue: bool = False,
    source_job_id: str | None = None,
) -> tuple[Job, ImportedPrompt]:
    session = await sessions.get(session_id)
    if source_job_id:
        parent = await jobs.get(source_job_id)
        if parent.session_id != session_id:
            raise ValueError(f"job {source_job_id} is not in session {session_id}")
    else:
        if not session.latest_job_id:
            raise ValueError(f"session {session_id} has no jobs to continue from")
        parent = await jobs.get(session.latest_job_id)

    handoff_text: str | None = None
    if parent.workspace_id:
        try:
            workspace = workspaces.get(parent.job_id)
            handoff_text = read_handoff(workspaces.layout(workspace))
        except FileNotFoundError:
            handoff_text = None

    next_title = title or f"{session.title} (iteration {parent.iteration + 1})"
    prompt_body = build_iteration_prompt(
        title=next_title,
        handoff_markdown=handoff_text,
        objective=objective,
    )
    prompt = ImportedPrompt(
        prompt_id=new_manual_prompt_id(),
        title=next_title,
        source=PromptKind.MANUAL,
        spec=spec_from_objective(objective or next_title),
        optimized_prompt=prompt_body,
        abstract=f"Continue session {session_id} from {parent.job_id}",
        tags=["session", "iterate"],
    )
    await prompts.save(prompt)

    job = await jobs.create_job(
        next_title,
        session_id=session_id,
        parent_job_id=parent.job_id,
        iteration=parent.iteration + 1,
    )
    job = await jobs.import_prompt(job.job_id, prompt.prompt_id)
    await sessions.record_job(job)

    if parent.workspace_id:
        try:
            workspaces.get(parent.job_id)
            seeded = workspaces.seed_project_from(
                source_job_id=parent.job_id,
                destination_job_id=job.job_id,
            )
            job = await jobs.set_workspace(job.job_id, seeded.workspace_id)
            if handoff_text:
                dest_layout = workspaces.layout(seeded)
                dest_layout.artifacts.mkdir(parents=True, exist_ok=True)
                (dest_layout.artifacts / "SESSION_HANDOFF.imported.md").write_text(
                    handoff_text, encoding="utf-8"
                )
        except FileNotFoundError:
            pass

    await jobs.record_event(
        job.job_id,
        EventType.SESSION_ITERATION,
        f"iteration {job.iteration} from {parent.job_id}",
        payload={
            "session_id": session_id,
            "parent_job_id": parent.job_id,
            "iteration": job.iteration,
        },
    )
    if queue:
        job = await jobs.enqueue(job.job_id)
    return job, prompt
