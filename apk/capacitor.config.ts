import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "io.github.ukf_hoppmann.storygame",
  appName: "Story Game",
  webDir: "dist",
  // Capacitor writes the arguments and results of every plugin call to the log,
  // the session token of the vault among them. So nothing is logged at all.
  loggingBehavior: "none",
  // The origin the backend allows for the app (CORS).
  server: { androidScheme: "https", hostname: "localhost" },
};

export default config;
