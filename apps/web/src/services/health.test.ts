import { describe, expect, it, vi } from "vitest";
import { getHealth, getSystemHealth } from "./health";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("health client", () => {
  it("parses /health", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      jsonResponse({
        status: "ok",
        service: "breach-sde-api",
        version: "0.1.0",
        timestamp: "2026-08-20T00:00:00Z",
        profile: "cpu",
        local_only: true,
      }),
    );
    const health = await getHealth(fetcher);
    expect(health.service).toBe("breach-sde-api");
    expect(fetcher).toHaveBeenCalledWith("/health");
  });

  it("parses /health/system placeholders", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      jsonResponse({
        api: "ok",
        storage: "ok",
        models: "not_configured",
        gpu: "not_configured",
        container_runtime: "not_configured",
        promptpiper: "not_configured",
        switchyard: "not_configured",
        suggested_profile: "cpu",
        data_root: "/tmp/BreachSDE",
        profile: "cpu",
        local_only: true,
      }),
    );
    const system = await getSystemHealth(fetcher);
    expect(system.switchyard).toBe("not_configured");
  });
});
