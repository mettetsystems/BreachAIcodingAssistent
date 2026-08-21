import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { listJobs, type JobSummary } from "../../services/jobs";
import { getJobReport, type JobReport } from "../../services/reports";

export function ReportsPage() {
  const { jobId } = useParams();
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [report, setReport] = useState<JobReport | null>(null);
  const [error, setError] = useState<string | null>(null);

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

  useEffect(() => {
    if (!jobId) {
      setReport(null);
      return;
    }
    let cancelled = false;
    getJobReport(jobId)
      .then((next) => {
        if (!cancelled) {
          setReport(next);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "report unavailable");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [jobId]);

  return (
    <section>
      <h1>Reports</h1>
      <p className="lede">
        Each job can write <code>artifacts/BREACH_REPORT.md</code> from observable actions. Hidden
        chain-of-thought is not stored.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
      <div className="grid">
        {jobs.map((job) => (
          <article className="card" key={job.job_id}>
            <h2>{job.title}</h2>
            <p className="status warn">{job.status}</p>
            <Link className="primary" to={`/reports/${encodeURIComponent(job.job_id)}`}>
              Open report
            </Link>
          </article>
        ))}
      </div>
      {report ? (
        <>
          <h2 className="section-title">BREACH_REPORT.md</h2>
          <p className="placeholder">
            {report.written ? "Written to workspace artifacts." : "Preview only — no workspace yet."}{" "}
            repairs {report.repairs}
          </p>
          <pre className="report">{report.markdown}</pre>
        </>
      ) : null}
    </section>
  );
}
