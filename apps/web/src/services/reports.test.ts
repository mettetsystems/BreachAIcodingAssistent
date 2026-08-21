import { describe, expect, it, vi } from "vitest";
import { getJobReport } from "./reports";

describe("reports client", () => {
  it("parses /jobs/:id/report", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          job_id: "job-1",
          markdown: "# BREACH_REPORT\n\n## Original Request\n",
          written: false,
          repairs: 0,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const report = await getJobReport("job-1", fetcher);
    expect(report.markdown).toContain("Original Request");
  });
});
