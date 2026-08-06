import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Dev-server proxy target. Override with BACKEND_ORIGIN when uvicorn runs on a
// different port than the default the README documents.
const backendOrigin = process.env.BACKEND_ORIGIN ?? "http://localhost:8000";
const backendWsOrigin = backendOrigin.replace(/^http/, "ws");

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": backendOrigin,
      "/ws": {
        target: backendWsOrigin,
        ws: true,
      },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
  },
});
