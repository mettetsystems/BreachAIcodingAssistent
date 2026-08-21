import { describe, expect, it, vi } from "vitest";
import { listModels } from "./models";

describe("models client", () => {
  it("parses /models", async () => {
    const fetcher = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          endpoints: [
            {
              name: "coder",
              role: "CODER",
              base_url: "http://127.0.0.1:8000/v1",
              model: "qwen-coder",
              status: "ok",
              detail: null,
            },
          ],
          gpu_role_mapping: { "RTX 5090": ["CODER"] },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const payload = await listModels(fetcher);
    expect(payload.endpoints[0]?.role).toBe("CODER");
    expect(payload.gpu_role_mapping["RTX 5090"]).toEqual(["CODER"]);
  });
});
