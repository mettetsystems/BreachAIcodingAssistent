import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  canCreateWorkspace,
  canDequeue,
  canEnqueue,
  canOrchestrate,
  canPlan,
  createWorkspace,
  dequeueJob,
  enqueueJob,
  listJobs,
  listQueue,
  orchestrateJob,
  planJob,
  runJobTests,
  snapshotWorkspace,
  type JobSummary,
} from "../../services/jobs";

export function JobsPage() {
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [queue, setQueue] = useState<JobSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null);

  async function refresh() {
    const [nextJobs, nextQueue] = await Promise.all([listJobs(), listQueue()]);
    setJobs(nextJobs);
    setQueue(nextQueue);
  }

  useEffect(() => {
    let cancelled = false;
    refresh()
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "jobs unavailable");
        }
      });
    const timer = window.setInterval(() => {
      void refresh().catch(() => undefined);
    }, 3000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  async function onPlan(jobId: string) {
    setError(null);
    setPending(jobId);
    try {
      await planJob(jobId);
      await refresh();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "plan failed");
    } finally {
      setPending(null);
    }
  }

  async function onOrchestrate(jobId: string) {
    setError(null);
    setPending(jobId);
    try {
      const result = await orchestrateJob(jobId);
      setError(result.status === "COMPLETED" ? null : `job ${result.status}`);
      await refresh();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "orchestrate failed");
    } finally {
      setPending(null);
    }
  }

  async function onWorkspace(jobId: string) {
    setError(null);
    setPending(jobId);
    try {
      await createWorkspace(jobId);
      await refresh();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "workspace failed");
    } finally {
      setPending(null);
    }
  }

  async function onTests(jobId: string) {
    setError(null);
    setPending(jobId);
    try {
      const tests = await runJobTests(jobId);
      setError(tests.result.passed ? null : `tests ${tests.result.summary}`);
      await refresh();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "tests failed");
    } finally {
      setPending(null);
    }
  }

  async function onSnapshot(jobId: string) {
    setError(null);
    setPending(jobId);
    try {
      await snapshotWorkspace(jobId);
      await refresh();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "snapshot failed");
    } finally {
      setPending(null);
    }
  }

  async function onEnqueue(jobId: string) {
    setError(null);
    setPending(jobId);
    try {
      await enqueueJob(jobId);
      await refresh();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "enqueue failed");
    } finally {
      setPending(null);
    }
  }

  async function onDequeue(jobId: string) {
    setError(null);
    setPending(jobId);
    try {
      await dequeueJob(jobId);
      await refresh();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "dequeue failed");
    } finally {
      setPending(null);
    }
  }

  return (
    <section>
      <h1>Jobs</h1>
      <p className="lede">
        Isolated workspaces live under Documents/BreachSDE/jobs. Orchestration is a
        deterministic engine; the model only advises among ready tasks. Overnight queue
        drains FIFO while the API is running.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}

      <h2 className="section-title">Overnight queue</h2>
      {queue.length === 0 ? (
        <p className="placeholder">Queue empty.</p>
      ) : (
        <ol className="events">
          {queue.map((job, index) => (
            <li key={job.job_id}>
              #{index + 1}{" "}
              <Link to={`/jobs/${encodeURIComponent(job.job_id)}`}>{job.title}</Link> ·{" "}
              {job.status}
              <button
                type="button"
                className="primary"
                disabled={pending === job.job_id}
                onClick={() => onDequeue(job.job_id)}
              >
                Remove
              </button>
            </li>
          ))}
        </ol>
      )}

      <h2 className="section-title">All jobs</h2>
      {jobs.length === 0 && !error ? <p className="placeholder">No jobs yet.</p> : null}
      <div className="grid">
        {jobs.map((job) => (
          <article className="card" key={job.job_id}>
            <h2>
              <Link to={`/jobs/${encodeURIComponent(job.job_id)}`}>{job.title}</Link>
            </h2>
            <p className="status warn">{job.status}</p>
            <p className="placeholder">{job.job_id}</p>
            {job.workspace_id ? (
              <p className="placeholder">workspace {job.workspace_id}</p>
            ) : null}
            {job.plan ? (
              <p className="placeholder">
                {job.plan.tasks.length} tasks · {job.plan.summary}
              </p>
            ) : null}
            {canPlan(job.status) ? (
              <button
                type="button"
                className="primary"
                disabled={pending === job.job_id}
                onClick={() => onPlan(job.job_id)}
              >
                Create plan
              </button>
            ) : null}
            {canCreateWorkspace(job) ? (
              <button
                type="button"
                className="primary"
                disabled={pending === job.job_id}
                onClick={() => onWorkspace(job.job_id)}
              >
                Create workspace
              </button>
            ) : null}
            {canOrchestrate(job) ? (
              <button
                type="button"
                className="primary"
                disabled={pending === job.job_id}
                onClick={() => onOrchestrate(job.job_id)}
              >
                Orchestrate
              </button>
            ) : null}
            {canEnqueue(job) ? (
              <button
                type="button"
                className="primary"
                disabled={pending === job.job_id}
                onClick={() => onEnqueue(job.job_id)}
              >
                Queue overnight
              </button>
            ) : null}
            {canDequeue(job) ? (
              <button
                type="button"
                className="primary"
                disabled={pending === job.job_id}
                onClick={() => onDequeue(job.job_id)}
              >
                Remove from queue
              </button>
            ) : null}
            {job.workspace_id ? (
              <button
                type="button"
                className="primary"
                disabled={pending === job.job_id}
                onClick={() => onSnapshot(job.job_id)}
              >
                Snapshot
              </button>
            ) : null}
            {job.workspace_id ? (
              <button
                type="button"
                className="primary"
                disabled={pending === job.job_id}
                onClick={() => onTests(job.job_id)}
              >
                Run tests
              </button>
            ) : null}
          </article>
        ))}
      </div>
    </section>
  );
}
