import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  canCancel,
  canDequeue,
  canEnqueue,
  canOrchestrate,
  canPause,
  canPlan,
  canResume,
  cancelJob,
  dequeueJob,
  effectivePipelineStatus,
  enqueueJob,
  getJob,
  getOrchestration,
  getWorkspaceFiles,
  listJobAgents,
  listJobEvents,
  orchestrateJob,
  pauseJob,
  planJob,
  resumeJob,
  runJobTests,
  subscribeJobEvents,
  type AuditEvent,
  type JobSummary,
} from "../../services/jobs";
import { JobPipeline } from "./JobPipeline";

export function JobPage() {
  const { jobId } = useParams();
  const [job, setJob] = useState<JobSummary | null>(null);
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [files, setFiles] = useState<string[]>([]);
  const [agents, setAgents] = useState<{ agent_id: string; task_id: string; role: string; status: string }[]>(
    [],
  );
  const [currentTask, setCurrentTask] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function refresh(id: string) {
    const next = await getJob(id);
    setJob(next);
    const [nextEvents, nextFiles, nextAgents] = await Promise.all([
      listJobEvents(id),
      getWorkspaceFiles(id),
      listJobAgents(id),
    ]);
    setEvents(nextEvents);
    setFiles(nextFiles);
    setAgents(nextAgents);
    try {
      const orch = await getOrchestration(id);
      const running = orch.tasks.find((task) => task.status === "RUNNING") ?? orch.tasks.find((task) => task.ready);
      setCurrentTask(running?.task_id ?? null);
    } catch {
      setCurrentTask(null);
    }
  }

  useEffect(() => {
    if (!jobId) {
      return;
    }
    let cancelled = false;
    refresh(jobId).catch((err: unknown) => {
      if (!cancelled) {
        setError(err instanceof Error ? err.message : "job unavailable");
      }
    });
    const close = subscribeJobEvents(jobId, () => {
      void refresh(jobId);
    });
    return () => {
      cancelled = true;
      close();
    };
  }, [jobId]);

  async function run(action: (id: string) => Promise<unknown>) {
    if (!jobId) {
      return;
    }
    setPending(true);
    setError(null);
    try {
      await action(jobId);
      await refresh(jobId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "action failed");
    } finally {
      setPending(false);
    }
  }

  if (!jobId) {
    return <p className="placeholder">Missing job.</p>;
  }
  if (!job) {
    return (
      <section>
        <h1>Job</h1>
        {error ? <p className="placeholder">{error}</p> : <p className="placeholder">Loading…</p>}
      </section>
    );
  }

  const lastTest = [...events].reverse().find((event) => event.event_type.includes("TEST"));
  const pipelineStatus = effectivePipelineStatus(job);

  return (
    <section>
      <p className="placeholder">
        <Link to="/jobs">Jobs</Link>
      </p>
      <h1>{job.title}</h1>
      <p className="lede">
        {job.job_id} · <span className="status warn">{job.status}</span>
        {job.paused_from ? ` (from ${job.paused_from})` : ""}
        {job.session_id ? ` · session ${job.session_id}` : ""}
        {job.iteration ? ` · iteration ${job.iteration}` : ""}
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
      <JobPipeline status={pipelineStatus} />
      <div className="actions">
        {canPlan(job.status) ? (
          <button type="button" className="primary" disabled={pending} onClick={() => run(planJob)}>
            Create plan
          </button>
        ) : null}
        {canOrchestrate(job) ? (
          <button type="button" className="primary" disabled={pending} onClick={() => run(orchestrateJob)}>
            Orchestrate
          </button>
        ) : null}
        {canEnqueue(job) ? (
          <button type="button" className="primary" disabled={pending} onClick={() => run(enqueueJob)}>
            Queue overnight
          </button>
        ) : null}
        {canDequeue(job) ? (
          <button type="button" className="primary" disabled={pending} onClick={() => run(dequeueJob)}>
            Remove from queue
          </button>
        ) : null}
        {canPause(job.status) ? (
          <button type="button" className="primary" disabled={pending} onClick={() => run(pauseJob)}>
            Pause
          </button>
        ) : null}
        {canResume(job.status) ? (
          <button type="button" className="primary" disabled={pending} onClick={() => run(resumeJob)}>
            Resume
          </button>
        ) : null}
        {canCancel(job.status) ? (
          <button type="button" className="primary" disabled={pending} onClick={() => run(cancelJob)}>
            Cancel
          </button>
        ) : null}
        {job.workspace_id ? (
          <button type="button" className="primary" disabled={pending} onClick={() => run(runJobTests)}>
            Run tests
          </button>
        ) : null}
        <Link className="primary" to={`/reports/${encodeURIComponent(job.job_id)}`}>
          Report
        </Link>
        {job.session_id ? (
          <Link className="primary" to={`/sessions/${encodeURIComponent(job.session_id)}`}>
            Session
          </Link>
        ) : null}
      </div>
      <div className="grid">
        <article className="card">
          <h2>Current task</h2>
          <p>{currentTask ?? "None running."}</p>
        </article>
        <article className="card">
          <h2>Active agents</h2>
          {agents.length === 0 ? (
            <p className="placeholder">None.</p>
          ) : (
            <ul>
              {agents.map((agent) => (
                <li key={agent.agent_id}>
                  {agent.role} · {agent.task_id} · {agent.status}
                </li>
              ))}
            </ul>
          )}
        </article>
        <article className="card">
          <h2>Modified files</h2>
          {files.length === 0 ? (
            <p className="placeholder">None yet.</p>
          ) : (
            <ul>
              {files.map((file) => (
                <li key={file}>{file}</li>
              ))}
            </ul>
          )}
        </article>
        <article className="card">
          <h2>Test status</h2>
          <p className="placeholder">{lastTest ? lastTest.message : "No tests recorded."}</p>
        </article>
      </div>
      <h2 className="section-title">Recent events</h2>
      <ul className="events">
        {events.length === 0 ? (
          <li className="placeholder">Waiting for events…</li>
        ) : (
          events
            .slice()
            .reverse()
            .slice(0, 40)
            .map((event) => (
              <li key={event.event_id}>
                {event.event_type} — {event.message}
              </li>
            ))
        )}
      </ul>
    </section>
  );
}
