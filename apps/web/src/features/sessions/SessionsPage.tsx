import { type FormEvent, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  archiveSession,
  getSession,
  getSessionHandoff,
  iterateSession,
  listSessions,
  type CodingSession,
  type SessionDetail,
} from "../../services/sessions";

export function SessionsPage() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<CodingSession[]>([]);
  const [detail, setDetail] = useState<SessionDetail | null>(null);
  const [handoff, setHandoff] = useState<string | null>(null);
  const [objective, setObjective] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function refreshList() {
    setSessions(await listSessions());
  }

  async function refreshDetail(id: string) {
    const next = await getSession(id);
    setDetail(next);
    try {
      const doc = await getSessionHandoff(id);
      setHandoff(doc.markdown);
    } catch {
      setHandoff(null);
    }
  }

  useEffect(() => {
    let cancelled = false;
    refreshList().catch((err: unknown) => {
      if (!cancelled) {
        setError(err instanceof Error ? err.message : "sessions unavailable");
      }
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!sessionId) {
      setDetail(null);
      setHandoff(null);
      return;
    }
    let cancelled = false;
    refreshDetail(sessionId).catch((err: unknown) => {
      if (!cancelled) {
        setError(err instanceof Error ? err.message : "session unavailable");
      }
    });
    return () => {
      cancelled = true;
    };
  }, [sessionId]);

  async function onIterate(event: FormEvent) {
    event.preventDefault();
    if (!sessionId) {
      return;
    }
    setPending(true);
    setError(null);
    try {
      const result = await iterateSession(sessionId, {
        objective: objective.trim() || undefined,
      });
      setObjective("");
      await refreshList();
      navigate(`/jobs/${encodeURIComponent(result.job.job_id)}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "iterate failed");
    } finally {
      setPending(false);
    }
  }

  async function onArchive() {
    if (!sessionId) {
      return;
    }
    setPending(true);
    setError(null);
    try {
      await archiveSession(sessionId);
      await refreshList();
      navigate("/sessions");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "archive failed");
    } finally {
      setPending(false);
    }
  }

  if (sessionId && detail) {
    return (
      <section>
        <p className="placeholder">
          <Link to="/sessions">Sessions</Link>
        </p>
        <h1>{detail.session.title}</h1>
        <p className="lede">
          {detail.session.session_id} · iteration {detail.session.iteration_count}
          {detail.session.latest_job_id
            ? ` · latest ${detail.session.latest_job_id}`
            : ""}
        </p>
        {error ? <p className="placeholder">{error}</p> : null}

        <form className="form" onSubmit={onIterate}>
          <label htmlFor="session-objective">Continue with new objective (optional)</label>
          <textarea
            id="session-objective"
            value={objective}
            onChange={(event) => setObjective(event.target.value)}
            rows={4}
            placeholder="What should the next iteration change or add?"
          />
          <div className="actions">
            <button type="submit" className="primary" disabled={pending}>
              Continue session
            </button>
            <button type="button" className="primary" disabled={pending} onClick={onArchive}>
              Archive
            </button>
            {detail.session.latest_job_id ? (
              <Link
                className="primary"
                to={`/jobs/${encodeURIComponent(detail.session.latest_job_id)}`}
              >
                Open latest job
              </Link>
            ) : null}
          </div>
        </form>

        <h2 className="section-title">Iterations</h2>
        <ul className="events">
          {detail.jobs.length === 0 ? (
            <li className="placeholder">No jobs yet.</li>
          ) : (
            detail.jobs.map((job) => (
              <li key={job.job_id}>
                <Link to={`/jobs/${encodeURIComponent(job.job_id)}`}>
                  #{job.iteration ?? "?"} · {job.title} · {job.status}
                </Link>
              </li>
            ))
          )}
        </ul>

        <h2 className="section-title">Session handoff</h2>
        {handoff ? (
          <pre className="report">{handoff}</pre>
        ) : (
          <p className="placeholder">
            No handoff document yet. Complete a job iteration to generate SESSION_HANDOFF.md.
          </p>
        )}
      </section>
    );
  }

  return (
    <section>
      <h1>Sessions</h1>
      <p className="lede">
        Return to a coding session, import its handoff document and codebase, and continue
        iterating. Session IDs are stored locally in SQLite.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
      {sessions.length === 0 ? (
        <p className="placeholder">No sessions yet. Start work from New Work to create one.</p>
      ) : (
        <ul className="events">
          {sessions.map((session) => (
            <li key={session.session_id}>
              <Link to={`/sessions/${encodeURIComponent(session.session_id)}`}>
                {session.title} · {session.session_id} · iter {session.iteration_count}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
