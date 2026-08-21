export type PromptSummary = {
  prompt_id: string;
  title: string;
  source: string;
  abstract: string;
  tags: string[];
};

export type ImportedPrompt = PromptSummary & {
  optimized_prompt: string;
};

export type StartedJob = {
  job: {
    job_id: string;
    title: string;
    status: string;
    prompt_id: string | null;
  };
  prompt: ImportedPrompt;
};

export async function listPrompts(fetcher: typeof fetch = fetch): Promise<PromptSummary[]> {
  const response = await fetcher("/prompts");
  if (!response.ok) {
    throw new Error(`prompts failed: ${response.status}`);
  }
  return (await response.json()) as PromptSummary[];
}

export async function createManualPrompt(
  title: string,
  optimizedPrompt: string,
  fetcher: typeof fetch = fetch,
): Promise<ImportedPrompt> {
  const response = await fetcher("/prompts/manual", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, optimized_prompt: optimizedPrompt }),
  });
  if (!response.ok) {
    throw new Error(`manual prompt failed: ${response.status}`);
  }
  return (await response.json()) as ImportedPrompt;
}

export async function startJobFromPrompt(
  promptId: string,
  fetcher: typeof fetch = fetch,
): Promise<StartedJob> {
  const response = await fetcher(`/prompts/${encodeURIComponent(promptId)}/jobs`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`start job failed: ${response.status}`);
  }
  return (await response.json()) as StartedJob;
}
