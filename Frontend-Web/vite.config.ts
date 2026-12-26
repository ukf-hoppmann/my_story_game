/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
// Imported (not read with fs), so Vite also restarts the dev server when it changes.
import pkg from "./package.json" with { type: "json" };

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Fixed when the server or the build starts; shown in the header menu.
  define: { __APP_VERSION__: JSON.stringify(pkg.version) },
  server: {
    // Requests arrive proxied via nginx with Host: storygame.localhost (see
    // configs/nginx/storygame.conf); "localhost" stays allowed too so direct
    // access on FRONTEND_HOST_PORT (bypassing the proxy) keeps working.
    allowedHosts: ["storygame.localhost", "localhost"],
    hmr: {
      host: "storygame.localhost",
      clientPort: 80,
      protocol: "ws",
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./tests/setupTests.ts"],
    globals: true,
  },
});
