export type HardwareReport = {
  architecture: string;
  cpu_model: string;
  cpu_cores: number;
  ram_bytes: number;
  disk_free_bytes: number;
  gpus: { name: string; index: number | null; vram_mib: number | null }[];
  driver: string | null;
  container_engine: string | null;
  container_available: boolean;
  container_version: string | null;
  configured_profile: string;
  suggested_profile: string;
  gpu_role_mapping: Record<string, string[]>;
  configured_concurrency: number;
  recommended_concurrency: number;
};

export async function getHardware(fetcher: typeof fetch = fetch): Promise<HardwareReport> {
  const response = await fetcher("/hardware");
  if (!response.ok) {
    throw new Error(`hardware failed: ${response.status}`);
  }
  return (await response.json()) as HardwareReport;
}
