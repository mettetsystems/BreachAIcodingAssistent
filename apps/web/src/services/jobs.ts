export type JobSummary = {
  job_id: string;
  title: string;
  status: string;
  updated_at: string;
  workspace_id?: string | null;
  paused_from?: string | null;
  plan?: { summary: string; tasks: { task_id: string; title: string }[] } | null;
  task_states?: Record<string, string>;
  repair_counts?: Record<string, number>;
  queued_at?: string | null;
  auto_run?: boolean;
  session_id?: string | null;
  parent_job_id?: string | null;
  iteration?: number;
};

export type AuditEvent = {
  event_id: string;
  event_type: string;
  timestamp: string;
  message: string;
  job_id?: string | null;
  task_id?: string | null;
};

export type PipelineMark = "done" | "active" | "todo";

export const PIPELINE_STEPS = [
  { id: "imported", label: "Imported" },
  { id: "planning", label: "Planning" },
  { id: "orchestrating", label: "Orchestrating" },
  { id: "executing", label: "Executing" },
  { id: "verifying", label: "Verifying" },
  { id: "complete", label: "Complete" },
] as const;

const REACHED: Record<(typeof PIPELINE_STEPS)[number]["id"], string[]> = {
  imported: [
    "PROMPT_IMPORTED",
    "VALIDATED",
    "QUEUED",
    "PLANNING",
    "PLAN_CREATED",
    "ORCHESTRATING",
    "EXECUTING",
    "REPAIRING",
    "VERIFYING",
    "COMPLETED",
  ],
  planning: [
    "PLANNING",
    "PLAN_CREATED",
    "ORCHESTRATING",
    "EXECUTING",
    "REPAIRING",
    "VERIFYING",
    "COMPLETED",
  ],
  orchestrating: ["ORCHESTRATING", "EXECUTING", "REPAIRING", "VERIFYING", "COMPLETED"],
  executing: ["EXECUTING", "REPAIRING", "VERIFYING", "COMPLETED"],
  verifying: ["VERIFYING", "COMPLETED"],
  complete: ["COMPLETED"],
};

const ACTIVE: Record<(typeof PIPELINE_STEPS)[number]["id"], string[]> = {
  imported: ["PROMPT_IMPORTED", "VALIDATED"],
  planning: ["PLANNING"],
  orchestrating: ["ORCHESTRATING"],
  executing: ["EXECUTING", "REPAIRING"],
  verifying: ["VERIFYING"],
  complete: ["COMPLETED"],
};

export function effectivePipelineStatus(job: Pick<JobSummary, "status" | "paused_from">): string {
  if (job.status === "PAUSED" && job.paused_from) {
    return job.paused_from;
  }
  return job.status;
}

export function pipelineMark(
  status: string,
  step: (typeof PIPELINE_STEPS)[number]["id"],
): PipelineMark {
  if (ACTIVE[step].includes(status)) {
    return "active";
  }
  if (REACHED[step].includes(status)) {
    return "done";
  }
  return "todo";
}

export function canPause(status: string): boolean {
  return [
    "PLANNING",
    "PLAN_CREATED",
    "ORCHESTRATING",
    "EXECUTING",
    "VERIFYING",
    "REPAIRING",
  ].includes(status);
}

export function canResume(status: string): boolean {
  return status === "PAUSED";
}

export function canCancel(status: string): boolean {
  return !["COMPLETED", "FAILED", "CANCELLED"].includes(status);
}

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

export function canOrchestrate(job: JobSummary): boolean {
  if (job.status === "PLAN_CREATED") {
    return true;
  }
  if (job.status === "PAUSED" && job.paused_from) {
    return [
      "PLAN_CREATED",
      "ORCHESTRATING",
      "EXECUTING",
      "VERIFYING",
      "REPAIRING",
    ].includes(job.paused_from);
  }
  return ["ORCHESTRATING", "EXECUTING", "VERIFYING", "REPAIRING"].includes(job.status);
}

export function canEnqueue(job: JobSummary): boolean {
  return ["PROMPT_IMPORTED", "VALIDATED", "PLAN_CREATED"].includes(job.status);
}

export function canDequeue(job: JobSummary): boolean {
  return job.status === "QUEUED";
}

export async function listQueue(fetcher: typeof fetch = fetch): Promise<JobSummary[]> {
  const response = await fetcher("/queue");
  if (!response.ok) {
    throw new Error(`queue failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary[];
}

export async function enqueueJob(jobId: string, fetcher: typeof fetch = fetch): Promise<JobSummary> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/queue`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`enqueue failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary;
}

export async function dequeueJob(jobId: string, fetcher: typeof fetch = fetch): Promise<JobSummary> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/queue`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(`dequeue failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary;
}

export async function orchestrateJob(
  jobId: string,
  fetcher: typeof fetch = fetch,
): Promise<{ status: string; tasks: { task_id: string; status: string }[] }> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/orchestrate`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`orchestrate failed: ${response.status}`);
  }
  return (await response.json()) as {
    status: string;
    tasks: { task_id: string; status: string }[];
  };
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

export async function getJob(jobId: string, fetcher: typeof fetch = fetch): Promise<JobSummary> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}`);
  if (!response.ok) {
    throw new Error(`job failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary;
}

export async function listJobEvents(
  jobId: string,
  fetcher: typeof fetch = fetch,
): Promise<AuditEvent[]> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/events`);
  if (!response.ok) {
    throw new Error(`events failed: ${response.status}`);
  }
  return (await response.json()) as AuditEvent[];
}

export async function pauseJob(jobId: string, fetcher: typeof fetch = fetch): Promise<JobSummary> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/pause`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`pause failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary;
}

export async function resumeJob(jobId: string, fetcher: typeof fetch = fetch): Promise<JobSummary> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/resume`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`resume failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary;
}

export async function cancelJob(jobId: string, fetcher: typeof fetch = fetch): Promise<JobSummary> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/cancel`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`cancel failed: ${response.status}`);
  }
  return (await response.json()) as JobSummary;
}

export async function getOrchestration(
  jobId: string,
  fetcher: typeof fetch = fetch,
): Promise<{ tasks: { task_id: string; status: string; ready: boolean }[] }> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/orchestration`);
  if (!response.ok) {
    throw new Error(`orchestration failed: ${response.status}`);
  }
  return (await response.json()) as {
    tasks: { task_id: string; status: string; ready: boolean }[];
  };
}

export async function listJobAgents(
  jobId: string,
  fetcher: typeof fetch = fetch,
): Promise<{ agent_id: string; task_id: string; role: string; status: string }[]> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/agents`);
  if (!response.ok) {
    throw new Error(`agents failed: ${response.status}`);
  }
  return (await response.json()) as {
    agent_id: string;
    task_id: string;
    role: string;
    status: string;
  }[];
}

export async function getWorkspaceFiles(
  jobId: string,
  fetcher: typeof fetch = fetch,
): Promise<string[]> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/workspace`);
  if (!response.ok) {
    return [];
  }
  const body = (await response.json()) as { files?: string[] };
  return body.files ?? [];
}

type EventStream = {
  onmessage: ((ev: MessageEvent) => void) | null;
  close: () => void;
};

export function subscribeJobEvents(
  jobId: string,
  onEvent: (event: AuditEvent) => void,
  sourceFactory: (url: string) => EventStream = (url) => new EventSource(url),
): () => void {
  const source = sourceFactory(`/jobs/${encodeURIComponent(jobId)}/events/stream`);
  source.onmessage = (message: MessageEvent) => {
    onEvent(JSON.parse(message.data as string) as AuditEvent);
  };
  return () => source.close();
}


