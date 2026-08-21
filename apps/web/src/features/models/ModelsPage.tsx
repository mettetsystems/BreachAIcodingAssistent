import { useEffect, useState } from "react";
import { listModels, type ModelsIndex } from "../../services/models";

function Status({ value }: { value: string }) {
  const cls = value === "ok" ? "ok" : "warn";
  return <p className={`status ${cls}`}>{value.replaceAll("_", " ")}</p>;
}

export function ModelsPage() {
  const [data, setData] = useState<ModelsIndex | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    listModels()
      .then((next) => {
        if (!cancelled) {
          setData(next);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "models unavailable");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const mapping = Object.entries(data?.gpu_role_mapping ?? {});

  return (
    <section>
      <h1>Models</h1>
      <p className="lede">
        Logical roles map to OpenAI-compatible endpoints. Coding traffic is direct; it never goes
        through Switchyard. GPU assignment is configuration, not code.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
      {data && data.endpoints.length === 0 ? (
        <p className="placeholder">No model endpoints configured (CPU profile default).</p>
      ) : null}
      <div className="grid">
        {data?.endpoints.map((endpoint) => (
          <article className="card" key={`${endpoint.name}-${endpoint.role}`}>
            <h2>{endpoint.name}</h2>
            <Status value={endpoint.status} />
            <p className="placeholder">
              {endpoint.role} · {endpoint.model}
            </p>
            <p className="placeholder">{endpoint.base_url}</p>
          </article>
        ))}
      </div>
      {mapping.length > 0 ? (
        <>
          <h2 className="section-title">GPU role mapping</h2>
          <div className="grid">
            {mapping.map(([gpu, roles]) => (
              <article className="card" key={gpu}>
                <h2>{gpu}</h2>
                <p className="placeholder">{roles.join(", ")}</p>
              </article>
            ))}
          </div>
        </>
      ) : null}
    </section>
  );
}
