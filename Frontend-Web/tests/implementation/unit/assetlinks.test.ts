// `.well-known/assetlinks.json` proves to Android that the app in apk/ and this
// website belong together; without a match the app shows a browser bar.
/// <reference types="node" />
import { readFileSync } from "node:fs";
import assetlinksSource from "../../../public/.well-known/assetlinks.json?raw";

const gradle = readFileSync("../apk/app/build.gradle.kts", "utf8");
const statements = JSON.parse(assetlinksSource) as {
  relation: string[];
  target: { namespace: string; package_name: string; sha256_cert_fingerprints: string[] };
}[];

describe("assetlinks.json", () => {
  it("names the application id of the Android project", () => {
    const applicationId = /applicationId = "([^"]+)"/.exec(gradle)?.[1];
    expect(applicationId).toBeDefined();
    expect(statements.map((statement) => statement.target.package_name)).toEqual([applicationId]);
  });

  it("allows that app to open the website, identified by a SHA-256 certificate fingerprint", () => {
    const [{ relation, target }] = statements;
    expect(relation).toEqual(["delegate_permission/common.handle_all_urls"]);
    expect(target.namespace).toBe("android_app");
    expect(target.sha256_cert_fingerprints).toHaveLength(1);
    expect(target.sha256_cert_fingerprints[0]).toMatch(/^([0-9A-F]{2}:){31}[0-9A-F]{2}$/);
  });
});
