import { type FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  createManualPrompt,
  listPrompts,
  startJobFromPrompt,
  type PromptSummary,
} from "../../services/prompts";

export function NewWorkPage() {
  const [prompts, setPrompts] = useState<PromptSummary[]>([]);
  const [title, setTitle] = useState("Health API");
  const [optimized, setOptimized] = useState("");
  const [queueOvernight, setQueueOvernight] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastJobId, setLastJobId] = useState<string | null>(null);

  async function refresh() {
    const next = await listPrompts();
    setPrompts(next);
  }

  useEffect(() => {
    let cancelled = false;
    listPrompts()
      .then((next) => {
        if (!cancelled) {
          setPrompts(next);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "prompts unavailable");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function onManualSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setStatus(null);
    try {
      const created = await createManualPrompt(title, optimized);
      const started = await startJobFromPrompt(created.prompt_id, { queue: queueOvernight });
      setLastJobId(started.job.job_id);
      setStatus(
        queueOvernight
          ? `Queued ${started.job.status} as ${started.job.job_id}`
          : `Imported ${started.job.status} as ${started.job.job_id}`,
      );
      await refresh();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "import failed");
    }
  }

  async function onStartExisting(promptId: string) {
    setError(null);
    setStatus(null);
    try {
      const started = await startJobFromPrompt(promptId, { queue: queueOvernight });
      setLastJobId(started.job.job_id);
      setStatus(
        queueOvernight
          ? `Queued ${started.job.status} as ${started.job.job_id}`
          : `Imported ${started.job.status} as ${started.job.job_id}`,
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "import failed");
    }
  }

  return (
    <section>
      <h1>New Work</h1>
      <p className="lede">
        Import a coding prompt from a local artifact folder, PromptPiperCode HTTP, or a
        manual paste.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
      {status ? <p className="status ok">{status}</p> : null}
      {lastJobId ? (
        <p>
          <Link to={`/jobs/${encodeURIComponent(lastJobId)}`}>Open job</Link>
        </p>
      ) : null}

      <form className="form" onSubmit={onManualSubmit}>
        <label htmlFor="prompt-title">Title</label>
        <input
          id="prompt-title"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          required
        />
        <label htmlFor="prompt-body">Optimized prompt</label>
        <textarea
          id="prompt-body"
          rows={8}
          value={optimized}
          onChange={(event) => setOptimized(event.target.value)}
          placeholder="Paste optimized_prompt.md or write the request here."
        />
        <label htmlFor="queue-overnight">
          <input
            id="queue-overnight"
            type="checkbox"
            checked={queueOvernight}
            onChange={(event) => setQueueOvernight(event.target.checked)}
          />{" "}
          Queue for overnight run
        </label>
        <button className="primary" type="submit">
          Import and create job
        </button>
      </form>

      <h2 className="section-title">Available prompts</h2>
      {prompts.length === 0 ? (
        <p className="placeholder">No prompts yet. Paste one above or configure PromptPiper.</p>
      ) : (
        <div className="grid">
          {prompts.map((prompt) => (
            <article className="card" key={prompt.prompt_id}>
              <h2>{prompt.title}</h2>
              <p className="status warn">{prompt.source}</p>
              <p className="placeholder">{prompt.prompt_id}</p>
              <button type="button" className="primary" onClick={() => onStartExisting(prompt.prompt_id)}>
                {queueOvernight ? "Queue job" : "Start job"}
              </button>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
