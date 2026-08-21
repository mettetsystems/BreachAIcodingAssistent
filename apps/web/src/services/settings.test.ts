import { describe, expect, it, vi } from "vitest";
import { getSettings, patchSettings } from "./settings";

function jsonResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}

describe("settings client", () => {
  it("parses /config", async () => {
    const payload = {
      profile: "cpu",
      local_only: true,
      planning_mode: "LOCAL",
      max_agent_concurrency: 2,
      max_task_repairs: 3,
      coding_network: "disabled",
      testing_network: "disabled",
      dependency_download: false,
      planning_network: "optional",
    };
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse(payload))
      .mockResolvedValueOnce(jsonResponse(payload));
    const settings = await getSettings(fetcher);
    expect(settings.coding_network).toBe("disabled");
    const updated = await patchSettings({ local_only: false }, fetcher);
    expect(updated.profile).toBe("cpu");
  });
});
