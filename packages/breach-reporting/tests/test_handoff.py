from breach_reporting.handoff import build_working_notes, render_session_handoff, truncate_notes


def test_truncate_notes() -> None:
    assert truncate_notes("short") == "short"
    long = "word " * 1000
    truncated = truncate_notes(long, limit=40)
    assert len(truncated) <= 40
    assert truncated.endswith("…")


def test_build_working_notes_observable_only() -> None:
    notes = build_working_notes(
        plan_summary="Scaffold API",
        architecture=["FastAPI"],
        task_titles=["create app", "tests"],
        event_messages=["planned", "executed"],
        test_summary="passed",
    )
    assert "Scaffold API" in notes
    assert "FastAPI" in notes
    assert "create app" in notes


def test_render_session_handoff() -> None:
    text = render_session_handoff(
        session_id="sess_x",
        job_id="job_y",
        title="Health",
        iteration=2,
        initial_prompt="Make /health",
        working_notes="Plan: done",
        files=["app.py", "test_app.py"],
    )
    assert "sess_x" in text
    assert "Make /health" in text
    assert "app.py" in text
    assert "Continue This Session" in text
