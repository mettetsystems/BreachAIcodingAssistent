export type RuntimeSettings = {
  profile: string;
  local_only: boolean;
  planning_mode: string;
  max_agent_concurrency: number;
  max_task_repairs: number;
  coding_network: string;
  testing_network: string;
  dependency_download: boolean;
  planning_network: string;
};

export async function getSettings(fetcher: typeof fetch = fetch): Promise<RuntimeSettings> {
  const response = await fetcher("/config");
  if (!response.ok) {
    throw new Error(`config failed: ${response.status}`);
  }
  return (await response.json()) as RuntimeSettings;
}

export async function patchSettings(
  body: Partial<RuntimeSettings>,
  fetcher: typeof fetch = fetch,
): Promise<RuntimeSettings> {
  const response = await fetcher("/config", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`config update failed: ${response.status}`);
  }
  return (await response.json()) as RuntimeSettings;
}
