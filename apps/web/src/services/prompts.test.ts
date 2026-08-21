import { describe, expect, it, vi } from "vitest";
import { createManualPrompt, listPrompts, startJobFromPrompt } from "./prompts";

describe("prompts client", () => {
  it("lists prompts and starts a job", async () => {
    const fetcher = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url === "/prompts" && (init?.method ?? "GET") === "GET") {
        return new Response(
          JSON.stringify([
            {
              prompt_id: "manual-health",
              title: "Health API",
              source: "manual",
              abstract: "",
              tags: [],
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url === "/prompts/manual-health/jobs") {
        return new Response(
          JSON.stringify({
            job: {
              job_id: "job-1",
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
              optimized_prompt: "# Health API",
            },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      return new Response("missing", { status: 404 });
    });
    const listed = await listPrompts(fetcher);
    expect(listed[0]?.prompt_id).toBe("manual-health");
    const started = await startJobFromPrompt("manual-health", fetcher);
    expect(started.job.status).toBe("PROMPT_IMPORTED");
  });

  it("creates a manual prompt", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          prompt_id: "manual-abc",
          title: "Health API",
          source: "manual",
          abstract: "",
          tags: [],
          optimized_prompt: "do it",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const created = await createManualPrompt("Health API", "do it", fetcher);
    expect(created.prompt_id).toBe("manual-abc");
  });
});
