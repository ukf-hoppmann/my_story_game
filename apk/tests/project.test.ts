// @vitest-environment node
// Settings of the project that protect the session and the shared code.
import { readFileSync } from "node:fs";
import config from "../capacitor.config";
import { SHARED_PACKAGES } from "../sharedCode";

const text = (path: string) => readFileSync(new URL(path, import.meta.url), "utf8");
const locked = (path: string, name: string): string =>
  JSON.parse(text(path)).packages[`node_modules/${name}`].version;

test.each(SHARED_PACKAGES)("%s has the version of the website", (name) => {
  expect(locked("../package-lock.json", name)).toBe(locked("../../Frontend-Web/package-lock.json", name));
});

test("Capacitor logs nothing: it would write the token of the vault into the log", () => {
  expect(config.loggingBehavior).toBe("none");
});

test("the app runs as https://localhost, the origin the backend allows", () => {
  expect(config.server).toEqual({ androidScheme: "https", hostname: "localhost" });
});

test("no backup and no plain HTTP", () => {
  const manifest = text("../android/app/src/main/AndroidManifest.xml");

  expect(manifest).toContain('android:allowBackup="false"');
  expect(manifest).toContain('android:usesCleartextTraffic="false"');
});
