import { describe, expect, it, vi } from "vitest";
import { runAllDiagnostics, runApiDiagnostic, runDiagnosticPart } from "./diagnostics";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("diagnostics", () => {
  it("passes API health when status is ok", async () => {
    const fetcher = vi.fn(async () =>
      jsonResponse({
        status: "ok",
        service: "breach-api",
        version: "0.1.0",
        timestamp: "2026-01-01T00:00:00Z",
        profile: "cpu",
        local_only: true,
      }),
    );
    const result = await runApiDiagnostic(fetcher);
    expect(result.status).toBe("pass");
    expect(result.detail).toContain("breach-api");
  });

  it("runs a single part through runDiagnosticPart", async () => {
    const fetcher = vi.fn(async (input: RequestInfo | URL) => {
      if (String(input) === "/config") {
        return jsonResponse({
          profile: "cpu",
          local_only: true,
          planning_mode: "LOCAL",
          max_agent_concurrency: 2,
          max_task_repairs: 3,
          coding_network: "disabled",
          testing_network: "disabled",
          dependency_download: false,
          planning_network: "optional",
        });
      }
      return new Response("missing", { status: 404 });
    });
    const results = await runDiagnosticPart("config", fetcher);
    expect(results).toHaveLength(1);
    expect(results[0]?.status).toBe("pass");
  });

  it("stops All early when API health fails", async () => {
    const fetcher = vi.fn(async () => new Response("down", { status: 503 }));
    const steps: string[] = [];
    const results = await runAllDiagnostics(fetcher, (step) => {
      steps.push(step.id);
    });
    expect(results[0]?.id).toBe("api");
    expect(results[0]?.status).toBe("fail");
    expect(steps).toEqual(["api"]);
  });

  it("walks the golden path when APIs succeed", async () => {
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      const method = init?.method ?? "GET";
      if (url === "/health") {
        return jsonResponse({
          status: "ok",
          service: "breach-api",
          version: "0.1.0",
          timestamp: "2026-01-01T00:00:00Z",
          profile: "cpu",
          local_only: true,
        });
      }
      if (url === "/health/system") {
        return jsonResponse({
          api: "ok",
          storage: "ok",
          models: "not_configured",
          gpu: "not_probed",
          container_runtime: "not_probed",
          promptpiper: "not_configured",
          switchyard: "not_configured",
          suggested_profile: "cpu",
          data_root: "/tmp/BreachSDE",
          profile: "cpu",
          local_only: true,
        });
      }
      if (url === "/config") {
        return jsonResponse({
          profile: "cpu",
          local_only: true,
          planning_mode: "LOCAL",
          max_agent_concurrency: 2,
          max_task_repairs: 3,
          coding_network: "disabled",
          testing_network: "disabled",
          dependency_download: false,
          planning_network: "optional",
        });
      }
      if (url === "/models") {
        return jsonResponse({ endpoints: [], gpu_role_mapping: {} });
      }
      if (url === "/hardware") {
        return jsonResponse({
          architecture: "x86_64",
          cpu_model: "test",
          cpu_cores: 4,
          ram_bytes: 8,
          disk_free_bytes: 8,
          gpus: [],
          driver: null,
          container_engine: null,
          container_available: false,
          container_version: null,
          configured_profile: "cpu",
          suggested_profile: "cpu",
          gpu_role_mapping: {},
          configured_concurrency: 2,
          recommended_concurrency: 2,
        });
      }
      if (url === "/prompts/manual" && method === "POST") {
        return jsonResponse({
          prompt_id: "manual-health",
          title: "Health API",
          source: "manual",
          abstract: "",
          tags: [],
          optimized_prompt: "Create FastAPI GET /health",
        });
      }
      if (url === "/prompts/manual-health/jobs" && method === "POST") {
        return jsonResponse({
          job: {
            job_id: "job-diag-1",
            title: "Health API",
            status: "PROMPT_IMPORTED",
            prompt_id: "manual-health",
          },
          prompt: {
            prompt_id: "manual-health",
            title: "Health API",
            source: "manual",
            abstract: "",
            tags: [],
            optimized_prompt: "Create FastAPI GET /health",
          },
        });
      }
      if (url === "/jobs/job-diag-1/plan" && method === "POST") {
        return jsonResponse({
          job_id: "job-diag-1",
          title: "Health API",
          status: "PLAN_CREATED",
          updated_at: "2026-01-01T00:00:00Z",
          plan: { summary: "health api", tasks: [{ task_id: "t1", title: "write app" }] },
        });
      }
      if (url === "/jobs/job-diag-1/workspace" && method === "POST") {
        return jsonResponse({
          workspace_id: "ws-1",
          files: [],
          snapshots: [],
        });
      }
      if (url === "/jobs/job-diag-1/orchestrate" && method === "POST") {
        return jsonResponse({
          status: "COMPLETED",
          tasks: [{ task_id: "t1", status: "COMPLETED" }],
        });
      }
      if (url === "/jobs/job-diag-1/workspace" && method === "GET") {
        return jsonResponse({
          files: ["app/main.py", "tests/test_health.py", "README.md"],
        });
      }
      if (url === "/jobs/job-diag-1/execute/tests" && method === "POST") {
        return jsonResponse({ result: { passed: true, summary: "1 passed" } });
      }
      if (url === "/jobs/job-diag-1/report") {
        return jsonResponse({
          job_id: "job-diag-1",
          markdown: "# Report\n\n## Original Request\n\nHealth API",
          written: true,
          repairs: 0,
        });
      }
      if (url === "/jobs/job-diag-1") {
        return jsonResponse({
          job_id: "job-diag-1",
          title: "Health API",
          status: "COMPLETED",
          updated_at: "2026-01-01T00:00:00Z",
        });
      }
      return new Response(`missing ${method} ${url}`, { status: 404 });
    });

    const results = await runAllDiagnostics(fetcher);
    expect(results.at(-1)?.id).toBe("all");
    expect(results.at(-1)?.status).toBe("pass");
    expect(results.some((step) => step.id === "orchestrate" && step.status === "pass")).toBe(
      true,
    );
  });
});
