/// <reference types="vitest/config" />
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { checkBackendUrl } from "./buildSettings.ts";
import { SHARED_PACKAGES, WEB_SOURCES } from "./sharedCode.ts";

const APP_FOLDER = fileURLToPath(new URL(".", import.meta.url));

export default defineConfig(({ command, mode }) => {
  // The address is not in the repository; a build without it would be useless.
  if (command === "build") {
    checkBackendUrl(loadEnv(mode, APP_FOLDER, "VITE_").VITE_API_BASE_URL);
  }
  return {
    plugins: [react()],
    resolve: { alias: { "@web": WEB_SOURCES }, dedupe: SHARED_PACKAGES },
    server: { fs: { allow: [APP_FOLDER, WEB_SOURCES] } },
    test: {
      environment: "jsdom",
      setupFiles: ["./tests/setupTests.ts"],
      globals: true,
    },
  };
});
