import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  canCreateWorkspace,
  canOrchestrate,
  canPlan,
  createWorkspace,
  listJobs,
  orchestrateJob,
  planJob,
  runJobTests,
  snapshotWorkspace,
  type JobSummary,
} from "../../services/jobs";

export function JobsPage() {
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null);

  async function refresh() {
    const next = await listJobs();
    setJobs(next);
  }

  useEffect(() => {
    let cancelled = false;
    listJobs()
      .then((next) => {
        if (!cancelled) {
          setJobs(next);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "jobs unavailable");
        }
      });
    return () => {
      cancelled = true;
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

  return (
    <section>
      <h1>Jobs</h1>
      <p className="lede">
        Isolated workspaces live under Documents/BreachSDE/jobs. Orchestration is a
        deterministic engine; the model only advises among ready tasks.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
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
