from __future__ import annotations

HANDOFF_FILENAME = "SESSION_HANDOFF.md"
HANDOFF_MAX_NOTES_CHARS = 2000


def truncate_notes(text: str, *, limit: int = HANDOFF_MAX_NOTES_CHARS) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: max(0, limit - 1)].rstrip() + "…"


def build_working_notes(
    *,
    plan_summary: str = "",
    architecture: list[str] | None = None,
    task_titles: list[str] | None = None,
    event_messages: list[str] | None = None,
    test_summary: str = "",
) -> str:
    """Observable working notes only — not hidden chain-of-thought."""
    parts: list[str] = []
    if plan_summary.strip():
        parts.append(f"Plan: {plan_summary.strip()}")
    if architecture:
        parts.append("Architecture: " + "; ".join(architecture[:8]))
    if task_titles:
        parts.append("Tasks: " + "; ".join(task_titles[:12]))
    if event_messages:
        notable = [message for message in event_messages if message.strip()][-12:]
        if notable:
            parts.append("Recent actions: " + " | ".join(notable))
    if test_summary.strip():
        parts.append(f"Tests: {test_summary.strip()}")
    if not parts:
        parts.append("No working notes recorded yet.")
    return truncate_notes("\n\n".join(parts))


def render_session_handoff(
    *,
    session_id: str,
    job_id: str,
    title: str,
    iteration: int,
    initial_prompt: str,
    working_notes: str,
    files: list[str],
) -> str:
    prompt = initial_prompt.strip() or "(not recorded)"
    notes = working_notes.strip() or "No working notes recorded yet."
    file_list = "\n".join(f"- `{path}`" for path in files[:80]) or "- (empty project)"
    more = ""
    if len(files) > 80:
        more = f"\n- …and {len(files) - 80} more files"
    return f"""# Session Handoff

Session `{session_id}` · Job `{job_id}` · Iteration **{iteration}** · {title}

This document is safe to import into a later iteration. It contains the initial prompt and a
truncated working summary built from observable plan/task/test signals — not hidden model
chain-of-thought.

## Initial Prompt

{prompt}

## Working Notes (truncated)

{notes}

## Codebase

The project tree for this iteration lives beside this file at `../project/`.

### Files

{file_list}{more}

## Continue This Session

1. Open **Sessions** in the operator UI, or call `POST /sessions/{session_id}/iterate`.
2. BreachSDE will create a new job iteration, copy `project/` forward, and seed the next
   prompt from this handoff (plus any new objective you provide).
3. Humans still review code and run Git; BreachSDE does not push to GitHub.
"""
