import { useEffect, useState } from "react";
import { getHardware, type HardwareReport } from "../../services/hardware";

function gib(bytes: number): string {
  return `${(bytes / 1024 ** 3).toFixed(1)} GiB`;
}

export function SystemPage() {
  const [data, setData] = useState<HardwareReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getHardware()
      .then((next) => {
        if (!cancelled) {
          setData(next);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "hardware unavailable");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const mapping = Object.entries(data?.gpu_role_mapping ?? {});

  return (
    <section>
      <h1>System</h1>
      <p className="lede">
        Hardware detection is advisory. Dual-GPU role mapping is profile YAML. Concurrency is never
        raised above the configured limit.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
      {data ? (
        <div className="grid">
          <article className="card">
            <h2>CPU</h2>
            <p>
              {data.cpu_model} · {data.cpu_cores} cores · {data.architecture}
            </p>
            <p className="placeholder">RAM {gib(data.ram_bytes)}</p>
            <p className="placeholder">Disk free {gib(data.disk_free_bytes)}</p>
          </article>
          <article className="card">
            <h2>Profile</h2>
            <p>
              configured {data.configured_profile}
              {data.suggested_profile !== data.configured_profile
                ? ` · suggested ${data.suggested_profile}`
                : ""}
            </p>
            <p className="placeholder">
              concurrency configured {data.configured_concurrency} · recommended{" "}
              {data.recommended_concurrency}
            </p>
          </article>
          <article className="card">
            <h2>Container runtime</h2>
            <p className={`status ${data.container_available ? "ok" : "warn"}`}>
              {data.container_available ? "ok" : "not configured"}
            </p>
            <p className="placeholder">
              {data.container_engine ?? "none"} {data.container_version ?? ""}
            </p>
          </article>
          {data.gpus.length === 0 ? (
            <article className="card">
              <h2>GPU</h2>
              <p className="placeholder">None detected. CPU profile is the software default.</p>
            </article>
          ) : (
            data.gpus.map((gpu) => (
              <article className="card" key={`${gpu.index}-${gpu.name}`}>
                <h2>{gpu.name}</h2>
                <p className="placeholder">
                  {gpu.vram_mib != null ? `${gpu.vram_mib} MiB` : "VRAM unknown"}
                  {data.driver ? ` · driver ${data.driver}` : ""}
                </p>
              </article>
            ))
          )}
        </div>
      ) : null}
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
