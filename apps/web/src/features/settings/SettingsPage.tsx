import { type FormEvent, useEffect, useState } from "react";
import { getSettings, patchSettings, type RuntimeSettings } from "../../services/settings";

export function SettingsPage() {
  const [settings, setSettings] = useState<RuntimeSettings | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getSettings()
      .then((next) => {
        if (!cancelled) {
          setSettings(next);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "settings unavailable");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!settings) {
      return;
    }
    setError(null);
    setStatus(null);
    try {
      const saved = await patchSettings({
        local_only: settings.local_only,
        planning_mode: settings.planning_mode,
        max_agent_concurrency: settings.max_agent_concurrency,
        max_task_repairs: settings.max_task_repairs,
        coding_network: settings.coding_network,
        testing_network: settings.testing_network,
        dependency_download: settings.dependency_download,
        planning_network: settings.planning_network,
      });
      setSettings(saved);
      setStatus("Saved. Local-only keeps coding and testing network disabled.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "save failed");
    }
  }

  if (!settings) {
    return (
      <section>
        <h1>Settings</h1>
        {error ? <p className="placeholder">{error}</p> : <p className="placeholder">Loading…</p>}
      </section>
    );
  }

  return (
    <section>
      <h1>Settings</h1>
      <p className="lede">
        Runtime policy is software-enforced. Profile <code>{settings.profile}</code> comes from
        YAML and is not edited here. Network flags are visible because coding and testing default
        to disabled.
      </p>
      {error ? <p className="placeholder">{error}</p> : null}
      {status ? <p className="status ok">{status}</p> : null}
      <form className="form" onSubmit={onSubmit}>
        <label>
          <input
            type="checkbox"
            checked={settings.local_only}
            onChange={(event) => setSettings({ ...settings, local_only: event.target.checked })}
          />{" "}
          Local only
        </label>
        <label htmlFor="planning-mode">Planning mode</label>
        <select
          id="planning-mode"
          value={settings.planning_mode}
          onChange={(event) => setSettings({ ...settings, planning_mode: event.target.value })}
        >
          <option value="LOCAL">LOCAL</option>
          <option value="HYBRID">HYBRID</option>
        </select>
        <label htmlFor="concurrency">Max agent concurrency</label>
        <input
          id="concurrency"
          type="number"
          min={1}
          value={settings.max_agent_concurrency}
          onChange={(event) =>
            setSettings({ ...settings, max_agent_concurrency: Number(event.target.value) })
          }
        />
        <label htmlFor="repairs">Max task repairs</label>
        <input
          id="repairs"
          type="number"
          min={0}
          value={settings.max_task_repairs}
          onChange={(event) =>
            setSettings({ ...settings, max_task_repairs: Number(event.target.value) })
          }
        />
        <label htmlFor="coding-network">Coding network</label>
        <select
          id="coding-network"
          value={settings.coding_network}
          onChange={(event) => setSettings({ ...settings, coding_network: event.target.value })}
        >
          <option value="disabled">disabled</option>
          <option value="optional">optional</option>
          <option value="enabled">enabled</option>
        </select>
        <label htmlFor="testing-network">Testing network</label>
        <select
          id="testing-network"
          value={settings.testing_network}
          onChange={(event) => setSettings({ ...settings, testing_network: event.target.value })}
        >
          <option value="disabled">disabled</option>
          <option value="optional">optional</option>
          <option value="enabled">enabled</option>
        </select>
        <label>
          <input
            type="checkbox"
            checked={settings.dependency_download}
            onChange={(event) =>
              setSettings({ ...settings, dependency_download: event.target.checked })
            }
          />{" "}
          Allow dependency download
        </label>
        <button className="primary" type="submit">
          Save
        </button>
      </form>
    </section>
  );
}
