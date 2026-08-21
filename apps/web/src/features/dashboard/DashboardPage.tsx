import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  getHealth,
  getSystemHealth,
  type HealthResponse,
  type SystemHealthResponse,
} from "../../services/health";
import { isActiveStatus, listJobs, type JobSummary } from "../../services/jobs";

function Status({ value }: { value: string }) {
  const cls = value === "ok" ? "ok" : "warn";
  return <div className={`status ${cls}`}>{value.replaceAll("_", " ")}</div>;
}

export function DashboardPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [system, setSystem] = useState<SystemHealthResponse | null>(null);
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([getHealth(), getSystemHealth(), listJobs()])
      .then(([nextHealth, nextSystem, nextJobs]) => {
        if (!cancelled) {
          setHealth(nextHealth);
          setSystem(nextSystem);
          setJobs(nextJobs);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "health unavailable");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const active = jobs.find((job) => isActiveStatus(job.status));

  return (
    <section>
      <h1>Dashboard</h1>
      <p className="lede">Local workstation status. Persistence is SQLite WAL under the data root.</p>
      {error ? <p className="placeholder">{error}</p> : null}
      <div className="grid">
        <article className="card">
          <h2>API</h2>
          <Status value={health?.status ?? "waiting"} />
          <p className="placeholder">
            {health ? `${health.service} ${health.version} · ${health.profile}` : "connecting"}
          </p>
        </article>
        <article className="card">
          <h2>Storage</h2>
          <Status value={system?.storage ?? "waiting"} />
        </article>
        <article className="card">
          <h2>Active job</h2>
          {active ? (
            <p>
              <Link to={`/jobs/${encodeURIComponent(active.job_id)}`}>{active.title}</Link>{" "}
              <span className="status warn">{active.status}</span>
            </p>
          ) : (
            <p className="placeholder">None.</p>
          )}
        </article>
        <article className="card">
          <h2>Recent jobs</h2>
          {jobs.length === 0 ? (
            <p className="placeholder">None yet.</p>
          ) : (
            <ul>
              {jobs.slice(0, 5).map((job) => (
                <li key={job.job_id}>
                  <Link to={`/jobs/${encodeURIComponent(job.job_id)}`}>{job.title}</Link> ·{" "}
                  {job.status}
                </li>
              ))}
            </ul>
          )}
        </article>
        <article className="card">
          <h2>Models</h2>
          <Status value={system?.models ?? "waiting"} />
        </article>
        <article className="card">
          <h2>GPU</h2>
          <Status value={system?.gpu ?? "waiting"} />
        </article>
        <article className="card">
          <h2>PromptPiper</h2>
          <Status value={system?.promptpiper ?? "waiting"} />
        </article>
        <article className="card">
          <h2>Switchyard</h2>
          <Status value={system?.switchyard ?? "waiting"} />
        </article>
      </div>
    </section>
  );
}
