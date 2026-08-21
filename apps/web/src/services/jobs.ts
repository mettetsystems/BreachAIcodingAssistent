export type JobSummary = {
  job_id: string;
  title: string;
  status: string;
  updated_at: string;
  workspace_id?: string | null;
  plan?: { summary: string; tasks: { task_id: string; title: string }[] } | null;
};

export async function listJobs(fetcher: typeof fetch = fetch): Promise<JobSummary[]> {
  const response = await fetcher("/jobs");
  if (!response.ok) {
    throw new Error(`jobs failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary[];
}

export async function planJob(jobId: string, fetcher: typeof fetch = fetch): Promise<JobSummary> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/plan`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`plan failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary;
}

export async function createWorkspace(
  jobId: string,
  fetcher: typeof fetch = fetch,
): Promise<{ workspace_id: string; files: string[]; snapshots: string[] }> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/workspace`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`workspace failed: ${response.status}`);
  }
  return (await response.json()) as { workspace_id: string; files: string[]; snapshots: string[] };
}

export async function snapshotWorkspace(
  jobId: string,
  fetcher: typeof fetch = fetch,
): Promise<{ snapshots: string[] }> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/workspace/snapshots`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  if (!response.ok) {
    throw new Error(`snapshot failed: ${response.status}`);
  }
  return (await response.json()) as { snapshots: string[] };
}

export function isActiveStatus(status: string): boolean {
  return !["COMPLETED", "FAILED", "CANCELLED"].includes(status);
}

export function canPlan(status: string): boolean {
  return status === "PROMPT_IMPORTED" || status === "VALIDATED";
}

export function canCreateWorkspace(job: JobSummary): boolean {
  return job.status === "PLAN_CREATED" && !job.workspace_id;
}

export async function runJobTests(
  jobId: string,
  fetcher: typeof fetch = fetch,
): Promise<{ result: { passed: boolean; summary: string } }> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/execute/tests`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  if (!response.ok) {
    throw new Error(`tests failed: ${response.status}`);
  }
  return (await response.json()) as { result: { passed: boolean; summary: string } };
}


