export type ModelEndpointStatus = {
  name: string;
  role: string;
  base_url: string;
  model: string;
  status: string;
  detail: string | null;
};

export type ModelsIndex = {
  endpoints: ModelEndpointStatus[];
  gpu_role_mapping: Record<string, string[]>;
};

export async function listModels(fetcher: typeof fetch = fetch): Promise<ModelsIndex> {
  const response = await fetcher("/models");
  if (!response.ok) {
    throw new Error(`models failed: ${response.status}`);
  }
  return (await response.json()) as ModelsIndex;
}
