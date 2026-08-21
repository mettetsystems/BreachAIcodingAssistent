import { describe, expect, it, vi } from "vitest";
import { getHardware } from "./hardware";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("hardware client", () => {
  it("parses /hardware", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      jsonResponse({
        architecture: "x86_64",
        cpu_model: "mock-cpu",
        cpu_cores: 8,
        ram_bytes: 17179869184,
        disk_free_bytes: 107374182400,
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
      }),
    );
    const report = await getHardware(fetcher);
    expect(report.suggested_profile).toBe("cpu");
    expect(report.recommended_concurrency).toBe(2);
    expect(fetcher).toHaveBeenCalledWith("/hardware");
  });
});
