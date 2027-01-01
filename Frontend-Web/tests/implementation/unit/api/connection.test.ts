import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  API_BASE_URL,
  ApiError,
  configureApi,
  fetchSceneImageBlob,
  listRuns,
  redeemAppLogin,
} from "../../../../src/api/client";
import { login } from "../../../../src/api/auth";

const DEFAULT_URL = API_BASE_URL;

function lastCall(): { url: string; init: RequestInit; headers: Record<string, string> } {
  const [url, init] = vi.mocked(fetch).mock.calls.at(-1)!;
  return { url: String(url), init: init!, headers: (init!.headers ?? {}) as Record<string, string> };
}

describe("API connection", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("{}", { status: 200 })));
  });

  afterEach(() => {
    configureApi({ baseUrl: DEFAULT_URL, sessionToken: null });
    vi.unstubAllGlobals();
  });

  it("uses the session cookie without a configuration", async () => {
    await listRuns();

    expect(lastCall().init.credentials).toBe("include");
    expect(lastCall().headers).not.toHaveProperty("Authorization");
  });

  it("sends the app's session as a header and no cookie", async () => {
    configureApi({ sessionToken: () => "token-1" });

    await listRuns();
    expect(lastCall().init.credentials).toBe("omit");
    expect(lastCall().headers.Authorization).toBe("Bearer token-1");

    await fetchSceneImageBlob("run-1", "image-1");
    expect(lastCall().init.credentials).toBe("omit");
    expect(lastCall().headers.Authorization).toBe("Bearer token-1");
  });

  it("sends no header while there is no token", async () => {
    configureApi({ sessionToken: () => null });

    await listRuns();

    expect(lastCall().init.credentials).toBe("omit");
    expect(lastCall().headers).not.toHaveProperty("Authorization");
  });

  it("uses the configured address everywhere and keeps what is not named", async () => {
    configureApi({ sessionToken: () => "token-1" });
    configureApi({ baseUrl: "https://backend.example" });
    const open = vi.fn();
    vi.stubGlobal("window", { location: { pathname: "/", search: "", assign: open } });

    await listRuns();
    expect(lastCall().url).toBe("https://backend.example/api/v1/runs");
    expect(lastCall().headers.Authorization).toBe("Bearer token-1");

    await fetchSceneImageBlob("run-1", "image-1");
    expect(lastCall().url).toBe("https://backend.example/api/v1/runs/run-1/scene-images/image-1/content");

    login();
    expect(open).toHaveBeenCalledWith(expect.stringContaining("https://backend.example/api/v1/auth/login?"));
  });

  it("exchanges a login code for a session", async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ session_token: "token-2" }), { status: 200 }));

    await expect(redeemAppLogin("code-1", "verifier-1")).resolves.toEqual({ session_token: "token-2" });

    expect(lastCall().url).toBe(`${DEFAULT_URL}/api/v1/auth/app/session`);
    expect(lastCall().init.method).toBe("POST");
    expect(JSON.parse(String(lastCall().init.body))).toEqual({ code: "code-1", verifier: "verifier-1" });
  });

  it("reports a refused exchange like every other failure", async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ error: "unauthorized" }), { status: 401 }));

    await expect(redeemAppLogin("code-1", "wrong")).rejects.toBeInstanceOf(ApiError);
  });
});
