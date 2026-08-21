export type HealthResponse = {
  status: string;
  service: string;
  version: string;
  timestamp: string;
  profile: string;
  local_only: boolean;
};

export type ComponentStatus = "ok" | "not_configured" | "not_probed" | "unreachable";

export type SystemHealthResponse = {
  api: string;
  storage: ComponentStatus;
  models: ComponentStatus;
  gpu: ComponentStatus;
  container_runtime: ComponentStatus;
  promptpiper: ComponentStatus;
  switchyard: ComponentStatus;
  suggested_profile: string;
  data_root: string;
  profile: string;
  local_only: boolean;
};

export async function getHealth(fetcher: typeof fetch = fetch): Promise<HealthResponse> {
  const response = await fetcher("/health");
  if (!response.ok) {
    throw new Error(`health failed: ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}

export async function getSystemHealth(
  fetcher: typeof fetch = fetch,
): Promise<SystemHealthResponse> {
  const response = await fetcher("/health/system");
  if (!response.ok) {
    throw new Error(`system health failed: ${response.status}`);
  }
  return (await response.json()) as SystemHealthResponse;
}
