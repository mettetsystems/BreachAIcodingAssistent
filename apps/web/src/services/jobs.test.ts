import { describe, expect, it, vi } from "vitest";
import {
  canCreateWorkspace,
  canOrchestrate,
  canPlan,
  createWorkspace,
  isActiveStatus,
  listJobs,
  orchestrateJob,
  pipelineMark,
  planJob,
  runJobTests,
  subscribeJobEvents,
} from "./jobs";

describe("jobs client", () => {
  it("parses /jobs", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify([
          {
            job_id: "2026-08-20_ab123",
            title: "Health API",
            status: "EXECUTING",
            updated_at: "2026-08-20T00:00:00Z",
          },
        ]),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const jobs = await listJobs(fetcher);
    expect(jobs[0]?.title).toBe("Health API");
    expect(isActiveStatus(jobs[0]?.status ?? "")).toBe(true);
  });

  it("plans a job", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          job_id: "job-1",
          title: "Health API",
          status: "PLAN_CREATED",
          updated_at: "2026-08-20T00:00:00Z",
          plan: { summary: "Health API", tasks: [{ task_id: "scaffold", title: "Scaffold" }] },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const job = await planJob("job-1", fetcher);
    expect(job.status).toBe("PLAN_CREATED");
    expect(canPlan("PROMPT_IMPORTED")).toBe(true);
    expect(canPlan("PLAN_CREATED")).toBe(false);
  });

  it("creates a workspace", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({ workspace_id: "job-1", files: [], snapshots: [] }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const workspace = await createWorkspace("job-1", fetcher);
    expect(workspace.workspace_id).toBe("job-1");
    expect(canCreateWorkspace({
        job_id: "job-1",
        title: "Health API",
        status: "PLAN_CREATED",
        updated_at: "2026-08-20T00:00:00Z",
      }),
    ).toBe(true);
  });

  it("runs workspace tests", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ result: { passed: true, summary: "passed" } }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    const tests = await runJobTests("job-1", fetcher);
    expect(tests.result.passed).toBe(true);
  });

  it("orchestrates a planned job", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          status: "COMPLETED",
          tasks: [{ task_id: "scaffold", status: "COMPLETED" }],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const result = await orchestrateJob("job-1", fetcher);
    expect(result.status).toBe("COMPLETED");
    expect(
      canOrchestrate({
        job_id: "job-1",
        title: "Health API",
        status: "PLAN_CREATED",
        updated_at: "2026-08-20T00:00:00Z",
      }),
    ).toBe(true);
  });

  it("marks pipeline steps from job status", () => {
    expect(pipelineMark("EXECUTING", "imported")).toBe("done");
    expect(pipelineMark("EXECUTING", "executing")).toBe("active");
    expect(pipelineMark("EXECUTING", "complete")).toBe("todo");
  });

  it("subscribes to SSE without a browser EventSource", () => {
    const received: string[] = [];
    const stream: {
      onmessage: ((ev: MessageEvent) => void) | null;
      close: () => void;
    } = {
      onmessage: null,
      close() {
        stream.onmessage = null;
      },
    };
    const close = subscribeJobEvents(
      "job-1",
      (event) => {
        received.push(event.event_type);
      },
      () => stream,
    );
    stream.onmessage?.({
      data: JSON.stringify({
        event_id: "e1",
        event_type: "JOB_CREATED",
        timestamp: "",
        message: "created",
      }),
    } as MessageEvent);
    expect(received).toEqual(["JOB_CREATED"]);
    close();
  });
});
