import { getHardware, type HardwareReport } from "./hardware";
import { getHealth, getSystemHealth } from "./health";
import {
  createWorkspace,
  getJob,
  getWorkspaceFiles,
  orchestrateJob,
  planJob,
  runJobTests,
} from "./jobs";
import { listModels, type ModelsIndex } from "./models";
import { createManualPrompt, startJobFromPrompt } from "./prompts";
import { getJobReport } from "./reports";
import { getSettings, type RuntimeSettings } from "./settings";

export type DiagnosticStatus = "idle" | "running" | "pass" | "fail";

export type DiagnosticPartId =
  | "api"
  | "storage"
  | "config"
  | "models"
  | "hardware"
  | "prompts"
  | "plan"
  | "workspace"
  | "orchestrate"
  | "execute"
  | "report"
  | "all";

export type DiagnosticResult = {
  id: DiagnosticPartId;
  label: string;
  status: DiagnosticStatus;
  detail: string;
  jobId?: string;
};

export const DIAGNOSTIC_PARTS: { id: DiagnosticPartId; label: string; description: string }[] = [
  { id: "api", label: "API health", description: "GET /health liveness" },
  { id: "storage", label: "Storage", description: "SQLite ping via /health/system" },
  { id: "config", label: "Config", description: "Resolved runtime settings" },
  { id: "models", label: "Models", description: "Probe configured endpoints" },
  { id: "hardware", label: "Hardware", description: "CPU/GPU/container inventory" },
  { id: "prompts", label: "Prompts", description: "Create a manual Health API prompt" },
  { id: "plan", label: "Plan", description: "Import prompt and create an execution plan" },
  { id: "workspace", label: "Workspace", description: "Provision an isolated job workspace" },
  { id: "orchestrate", label: "Orchestrate", description: "Run coding agents to completion" },
  { id: "execute", label: "Execute tests", description: "Run allowlisted tests in the workspace" },
  { id: "report", label: "Report", description: "Generate BREACH_REPORT.md" },
  {
    id: "all",
    label: "All",
    description: "Full Health API golden path: prompt → plan → code → test → report",
  },
];

export const GOLDEN_PROMPT_TITLE = "Health API";
export const GOLDEN_PROMPT_BODY =
  "Create FastAPI GET /health returning status ok. Include pytest coverage and a short README.";

export type DiagnosticFetcher = typeof fetch;

function ok(id: DiagnosticPartId, label: string, detail: string, jobId?: string): DiagnosticResult {
  return { id, label, status: "pass", detail, jobId };
}

function fail(id: DiagnosticPartId, label: string, detail: string, jobId?: string): DiagnosticResult {
  return { id, label, status: "fail", detail, jobId };
}

async function seedPromptAndJob(
  fetcher: DiagnosticFetcher,
): Promise<{ promptId: string; jobId: string }> {
  const prompt = await createManualPrompt(GOLDEN_PROMPT_TITLE, GOLDEN_PROMPT_BODY, fetcher);
  const started = await startJobFromPrompt(prompt.prompt_id, { queue: false }, fetcher);
  return { promptId: prompt.prompt_id, jobId: started.job.job_id };
}

export async function runApiDiagnostic(fetcher: DiagnosticFetcher = fetch): Promise<DiagnosticResult> {
  const label = "API health";
  try {
    const health = await getHealth(fetcher);
    if (health.status !== "ok") {
      return fail("api", label, `unexpected status ${health.status}`);
    }
    return ok("api", label, `${health.service} ${health.version} · profile ${health.profile}`);
  } catch (err: unknown) {
    return fail("api", label, err instanceof Error ? err.message : "API health failed");
  }
}

export async function runStorageDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Storage";
  try {
    const system = await getSystemHealth(fetcher);
    if (system.storage !== "ok") {
      return fail("storage", label, `storage=${system.storage}; data_root=${system.data_root}`);
    }
    return ok("storage", label, `ok · ${system.data_root}`);
  } catch (err: unknown) {
    return fail("storage", label, err instanceof Error ? err.message : "storage check failed");
  }
}

export async function runConfigDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Config";
  try {
    const settings: RuntimeSettings = await getSettings(fetcher);
    return ok(
      "config",
      label,
      `profile=${settings.profile} local_only=${settings.local_only} planning=${settings.planning_mode}`,
    );
  } catch (err: unknown) {
    return fail("config", label, err instanceof Error ? err.message : "config failed");
  }
}

export async function runModelsDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Models";
  try {
    const models: ModelsIndex = await listModels(fetcher);
    const summary = models.endpoints
      .map((endpoint) => `${endpoint.name}:${endpoint.status}`)
      .join(", ");
    const bad = models.endpoints.filter(
      (endpoint) => endpoint.status !== "ok" && endpoint.status !== "not_configured",
    );
    if (bad.length > 0) {
      return fail("models", label, summary || "no endpoints");
    }
    return ok(
      "models",
      label,
      summary || "no endpoints configured (CPU mock path is fine)",
    );
  } catch (err: unknown) {
    return fail("models", label, err instanceof Error ? err.message : "models probe failed");
  }
}

export async function runHardwareDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Hardware";
  try {
    const hardware: HardwareReport = await getHardware(fetcher);
    return ok(
      "hardware",
      label,
      `${hardware.architecture} · ${hardware.cpu_cores} cores · ${hardware.gpus.length} GPU(s) · suggested ${hardware.suggested_profile}`,
    );
  } catch (err: unknown) {
    return fail("hardware", label, err instanceof Error ? err.message : "hardware failed");
  }
}

export async function runPromptsDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Prompts";
  try {
    const prompt = await createManualPrompt(GOLDEN_PROMPT_TITLE, GOLDEN_PROMPT_BODY, fetcher);
    return ok("prompts", label, `created ${prompt.prompt_id}`);
  } catch (err: unknown) {
    return fail("prompts", label, err instanceof Error ? err.message : "prompt create failed");
  }
}

export async function runPlanDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Plan";
  try {
    const { jobId } = await seedPromptAndJob(fetcher);
    const job = await planJob(jobId, fetcher);
    if (job.status !== "PLAN_CREATED" || !job.plan) {
      return fail("plan", label, `status=${job.status}`, jobId);
    }
    return ok("plan", label, `${job.plan.tasks.length} tasks · ${job.plan.summary}`, jobId);
  } catch (err: unknown) {
    return fail("plan", label, err instanceof Error ? err.message : "plan failed");
  }
}

export async function runWorkspaceDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Workspace";
  try {
    const { jobId } = await seedPromptAndJob(fetcher);
    await planJob(jobId, fetcher);
    const workspace = await createWorkspace(jobId, fetcher);
    const files = await getWorkspaceFiles(jobId, fetcher);
    return ok(
      "workspace",
      label,
      `${workspace.workspace_id} · ${files.length} files`,
      jobId,
    );
  } catch (err: unknown) {
    return fail("workspace", label, err instanceof Error ? err.message : "workspace failed");
  }
}

export async function runOrchestrateDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Orchestrate";
  try {
    const { jobId } = await seedPromptAndJob(fetcher);
    await planJob(jobId, fetcher);
    const result = await orchestrateJob(jobId, fetcher);
    if (result.status !== "COMPLETED") {
      return fail("orchestrate", label, `status=${result.status}`, jobId);
    }
    const files = await getWorkspaceFiles(jobId, fetcher);
    return ok(
      "orchestrate",
      label,
      `COMPLETED · ${result.tasks.length} tasks · ${files.length} files`,
      jobId,
    );
  } catch (err: unknown) {
    return fail("orchestrate", label, err instanceof Error ? err.message : "orchestrate failed");
  }
}

export async function runExecuteDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Execute tests";
  try {
    const { jobId } = await seedPromptAndJob(fetcher);
    await planJob(jobId, fetcher);
    await orchestrateJob(jobId, fetcher);
    const tests = await runJobTests(jobId, fetcher);
    if (!tests.result.passed) {
      return fail("execute", label, tests.result.summary, jobId);
    }
    return ok("execute", label, tests.result.summary, jobId);
  } catch (err: unknown) {
    return fail("execute", label, err instanceof Error ? err.message : "execute tests failed");
  }
}

export async function runReportDiagnostic(
  fetcher: DiagnosticFetcher = fetch,
): Promise<DiagnosticResult> {
  const label = "Report";
  try {
    const { jobId } = await seedPromptAndJob(fetcher);
    await planJob(jobId, fetcher);
    await orchestrateJob(jobId, fetcher);
    const report = await getJobReport(jobId, fetcher);
    if (!report.written || !report.markdown.includes("Original Request")) {
      return fail("report", label, "report missing expected sections", jobId);
    }
    return ok("report", label, `written=${report.written} · ${report.markdown.length} chars`, jobId);
  } catch (err: unknown) {
    return fail("report", label, err instanceof Error ? err.message : "report failed");
  }
}

export async function runAllDiagnostics(
  fetcher: DiagnosticFetcher = fetch,
  onStep?: (result: DiagnosticResult) => void,
): Promise<DiagnosticResult[]> {
  const results: DiagnosticResult[] = [];
  const record = (result: DiagnosticResult) => {
    results.push(result);
    onStep?.(result);
  };

  record(await runApiDiagnostic(fetcher));
  if (results.at(-1)?.status === "fail") {
    return results;
  }
  record(await runStorageDiagnostic(fetcher));
  record(await runConfigDiagnostic(fetcher));
  record(await runModelsDiagnostic(fetcher));
  record(await runHardwareDiagnostic(fetcher));

  let jobId: string | undefined;
  try {
    const prompt = await createManualPrompt(GOLDEN_PROMPT_TITLE, GOLDEN_PROMPT_BODY, fetcher);
    record(ok("prompts", "Prompts", `created ${prompt.prompt_id}`));
    const started = await startJobFromPrompt(prompt.prompt_id, { queue: false }, fetcher);
    jobId = started.job.job_id;

    const planned = await planJob(jobId, fetcher);
    if (planned.status !== "PLAN_CREATED" || !planned.plan) {
      record(fail("plan", "Plan", `status=${planned.status}`, jobId));
      return results;
    }
    record(ok("plan", "Plan", `${planned.plan.tasks.length} tasks · ${planned.plan.summary}`, jobId));

    const workspace = await createWorkspace(jobId, fetcher);
    record(ok("workspace", "Workspace", workspace.workspace_id, jobId));

    const orch = await orchestrateJob(jobId, fetcher);
    if (orch.status !== "COMPLETED") {
      record(fail("orchestrate", "Orchestrate", `status=${orch.status}`, jobId));
      return results;
    }
    const files = await getWorkspaceFiles(jobId, fetcher);
    const expected = ["app/main.py", "tests/test_health.py", "README.md"];
    const missing = expected.filter((name) => !files.includes(name));
    if (missing.length > 0) {
      record(fail("orchestrate", "Orchestrate", `missing files: ${missing.join(", ")}`, jobId));
      return results;
    }
    record(
      ok("orchestrate", "Orchestrate", `COMPLETED · files ${expected.join(", ")}`, jobId),
    );

    const tests = await runJobTests(jobId, fetcher);
    if (!tests.result.passed) {
      record(fail("execute", "Execute tests", tests.result.summary, jobId));
      return results;
    }
    record(ok("execute", "Execute tests", tests.result.summary, jobId));

    const report = await getJobReport(jobId, fetcher);
    if (!report.written || !report.markdown.includes("Original Request")) {
      record(fail("report", "Report", "report incomplete", jobId));
      return results;
    }
    record(ok("report", "Report", `written · job ${jobId}`, jobId));

    const finalJob = await getJob(jobId, fetcher);
    record(
      ok(
        "all",
        "All",
        `Health API golden path passed · job ${finalJob.job_id} · ${finalJob.status}`,
        jobId,
      ),
    );
  } catch (err: unknown) {
    record(
      fail(
        "all",
        "All",
        err instanceof Error ? err.message : "golden path failed",
        jobId,
      ),
    );
  }
  return results;
}

export async function runDiagnosticPart(
  id: DiagnosticPartId,
  fetcher: DiagnosticFetcher = fetch,
  onStep?: (result: DiagnosticResult) => void,
): Promise<DiagnosticResult[]> {
  switch (id) {
    case "api":
      return [await runApiDiagnostic(fetcher)];
    case "storage":
      return [await runStorageDiagnostic(fetcher)];
    case "config":
      return [await runConfigDiagnostic(fetcher)];
    case "models":
      return [await runModelsDiagnostic(fetcher)];
    case "hardware":
      return [await runHardwareDiagnostic(fetcher)];
    case "prompts":
      return [await runPromptsDiagnostic(fetcher)];
    case "plan":
      return [await runPlanDiagnostic(fetcher)];
    case "workspace":
      return [await runWorkspaceDiagnostic(fetcher)];
    case "orchestrate":
      return [await runOrchestrateDiagnostic(fetcher)];
    case "execute":
      return [await runExecuteDiagnostic(fetcher)];
    case "report":
      return [await runReportDiagnostic(fetcher)];
    case "all":
      return runAllDiagnostics(fetcher, onStep);
    default:
      return [fail(id, id, "unknown diagnostic part")];
  }
}
