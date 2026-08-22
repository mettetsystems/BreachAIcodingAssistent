import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 18781,
    proxy: {
      "/health": "http://127.0.0.1:18780",
      "/jobs": "http://127.0.0.1:18780",
      "/queue": "http://127.0.0.1:18780",
      "/prompts": "http://127.0.0.1:18780",
      "/models": "http://127.0.0.1:18780",
      "/hardware": "http://127.0.0.1:18780",
      "/config": "http://127.0.0.1:18780",
    },
  },
  preview: {
    host: "127.0.0.1",
    port: 18781,
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
  },
});
