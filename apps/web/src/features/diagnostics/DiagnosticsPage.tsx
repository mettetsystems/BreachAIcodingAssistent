import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  DIAGNOSTIC_PARTS,
  runDiagnosticPart,
  type DiagnosticPartId,
  type DiagnosticResult,
  type DiagnosticStatus,
} from "../../services/diagnostics";

function statusClass(status: DiagnosticStatus): string {
  if (status === "pass") {
    return "ok";
  }
  if (status === "fail" || status === "running") {
    return "warn";
  }
  return "";
}

export function DiagnosticsPage() {
  const [results, setResults] = useState<Partial<Record<DiagnosticPartId, DiagnosticResult>>>({});
  const [log, setLog] = useState<DiagnosticResult[]>([]);
  const [running, setRunning] = useState<DiagnosticPartId | null>(null);
  const [error, setError] = useState<string | null>(null);

  const lastJobId = useMemo(() => {
    for (let index = log.length - 1; index >= 0; index -= 1) {
      const jobId = log[index]?.jobId;
      if (jobId) {
        return jobId;
      }
    }
    return null;
  }, [log]);

  async function runPart(id: DiagnosticPartId) {
    setError(null);
    setRunning(id);
    setResults((prev) => ({
      ...prev,
      [id]: { id, label: id, status: "running", detail: "running…" },
    }));
    try {
      const next = await runDiagnosticPart(id, fetch, (step) => {
        setResults((prev) => ({ ...prev, [step.id]: step }));
        setLog((prev) => [...prev, step]);
      });
      setResults((prev) => {
        const copy = { ...prev };
        for (const step of next) {
          copy[step.id] = step;
        }
        return copy;
      });
      if (id !== "all") {
        setLog((prev) => [...prev, ...next]);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "diagnostic failed");
    } finally {
      setRunning(null);
    }
  }

  return (
    <section>
      <h1>Diagnostics</h1>
      <p className="lede">
        Run automated probes against local BreachSDE parts. <strong>All</strong> walks the CPU
        Health API golden path: prompt → plan → workspace → orchestrate → tests → report.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
      {lastJobId ? (
        <p>
          Last diagnostic job:{" "}
          <Link to={`/jobs/${encodeURIComponent(lastJobId)}`}>{lastJobId}</Link>
          {" · "}
          <Link to={`/reports/${encodeURIComponent(lastJobId)}`}>Report</Link>
        </p>
      ) : null}

      <div className="actions">
        {DIAGNOSTIC_PARTS.map((part) => (
          <button
            key={part.id}
            type="button"
            className="primary"
            disabled={running !== null}
            onClick={() => void runPart(part.id)}
            title={part.description}
          >
            {running === part.id ? `Running ${part.label}…` : part.label}
          </button>
        ))}
      </div>

      <div className="grid">
        {DIAGNOSTIC_PARTS.map((part) => {
          const result = results[part.id];
          const status = result?.status ?? "idle";
          return (
            <article className="card" key={part.id}>
              <h2>{part.label}</h2>
              <div className={`status ${statusClass(status)}`}>{status}</div>
              <p className="placeholder">{part.description}</p>
              {result?.detail ? <p>{result.detail}</p> : null}
              {result?.jobId ? (
                <p className="placeholder">
                  <Link to={`/jobs/${encodeURIComponent(result.jobId)}`}>Open job</Link>
                </p>
              ) : null}
            </article>
          );
        })}
      </div>

      <h2 className="section-title">Run log</h2>
      {log.length === 0 ? (
        <p className="placeholder">No diagnostics run yet.</p>
      ) : (
        <ul className="events">
          {[...log].reverse().map((entry, index) => (
            <li key={`${entry.id}-${index}-${entry.detail}`}>
              <span className={`status ${statusClass(entry.status)}`}>{entry.status}</span>{" "}
              {entry.label} — {entry.detail}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
