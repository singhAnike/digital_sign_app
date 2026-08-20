import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In Docker Compose, the backend is reachable by service name ("backend"),
// not localhost - set VITE_API_PROXY_TARGET to override for that environment.
const apiProxyTarget = process.env.VITE_API_PROXY_TARGET || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      "/api": {
        target: apiProxyTarget,
        changeOrigin: true,
      },
    },
  },
});
