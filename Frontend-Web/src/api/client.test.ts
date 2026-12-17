import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  checkHealth,
  listRuns,
  playTurn,
  reportFrontendError,
  setAuthHeaderProvider,
  setTurnPollInterval,
} from "./client";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("client", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    setAuthHeaderProvider(null);
    vi.unstubAllGlobals();
  });

  it("returns the parsed JSON body on success", async () => {
    vi.mocked(fetch).mockResolvedValue(jsonResponse(200, { status: "ok" }));

    await expect(checkHealth()).resolves.toEqual({ status: "ok" });
  });

  it("returns undefined for a 204 response instead of parsing a body", async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(null, { status: 204 }));

    await expect(checkHealth()).resolves.toBeUndefined();
  });

  it("throws an ApiError carrying the backend's error envelope on failure", async () => {
    vi.mocked(fetch).mockResolvedValue(
      jsonResponse(409, { error: "run_not_active", detail: "Run ist nicht aktiv." }),
    );

    const error = await checkHealth().catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 409,
      code: "run_not_active",
      message: "Run ist nicht aktiv.",
    });
  });

  it("falls back to a generic error body when the response isn't valid JSON", async () => {
    vi.mocked(fetch).mockResolvedValue(
      new Response("not json", { status: 500, statusText: "Internal Server Error" }),
    );

    const error = await checkHealth().catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 500, code: "unknown_error" });
  });

  it("attaches the auth header from the injected provider to every request", async () => {
    setAuthHeaderProvider(() => ({ Authorization: "Bearer test-token" }));
    vi.mocked(fetch).mockResolvedValue(jsonResponse(200, { runs: [] }));

    await listRuns();

    const [, init] = vi.mocked(fetch).mock.calls[0];
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer test-token");
  });

  it("posts a frontend-tooling-error report to the diagnostics endpoint", async () => {
    setAuthHeaderProvider(() => ({ Authorization: "Bearer test-token" }));
    vi.mocked(fetch).mockResolvedValue(new Response(null, { status: 204 }));

    await reportFrontendError({
      source: "wizard.handleCreateProposal",
      message: "Failed to fetch",
      url: "https://story-game.example/wizard",
      user_agent: "test-agent/1.0",
    });

    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(url).toContain("/api/v1/diagnostics/frontend-errors");
    expect(init?.method).toBe("POST");
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer test-token");
    expect(JSON.parse(init?.body as string)).toEqual({
      source: "wizard.handleCreateProposal",
      message: "Failed to fetch",
      url: "https://story-game.example/wizard",
      user_agent: "test-agent/1.0",
    });
  });
});

describe("playTurn", () => {
  const RUN = "run-1";
  const turnResult = {
    state: {},
    continuation: { narration: "Du gehst.", options: ["Weiter"] },
    proposed_change_count: 0,
    summary_failed: false,
    summary_failure_message: null,
  };

  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
    setTurnPollInterval(0);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("submits the turn, polls the input until it is done and returns its result", async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(jsonResponse(202, { input_id: "in-1", status: "pending" }))
      .mockResolvedValueOnce(jsonResponse(200, { input_id: "in-1", status: "pending", result: null }))
      .mockResolvedValueOnce(
        jsonResponse(200, { input_id: "in-1", status: "done", error: null, result: turnResult }),
      );

    await expect(playTurn(RUN, { player_input: "Ich gehe." })).resolves.toEqual(turnResult);

    const calls = vi.mocked(fetch).mock.calls;
    expect(calls).toHaveLength(3);
    expect(String(calls[0][0])).toMatch(/\/api\/v1\/runs\/run-1\/turns$/);
    expect(calls[0][1]).toMatchObject({ method: "POST" });
    expect(String(calls[1][0])).toMatch(/\/api\/v1\/runs\/run-1\/inputs\/in-1$/);
  });

  it("rejects with the input's error kind and message when the turn failed", async () => {
    vi.mocked(fetch)
      .mockResolvedValueOnce(jsonResponse(202, { input_id: "in-1", status: "pending" }))
      .mockResolvedValueOnce(
        jsonResponse(200, {
          input_id: "in-1",
          status: "failed",
          error: { kind: "model_timeout", message: "Zeitlimit.", timeout_seconds: 600 },
          result: null,
        }),
      );

    const error = await playTurn(RUN, { player_input: "Ich gehe." }).catch(
      (caught: unknown) => caught,
    );

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ code: "model_timeout", message: "Zeitlimit." });
  });

  it("passes a rejected submission (e.g. 409 turn_in_progress) through", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      jsonResponse(409, { error: "turn_in_progress", detail: "Es läuft bereits ein Zug." }),
    );

    const error = await playTurn(RUN, { player_input: "x" }).catch((caught: unknown) => caught);

    expect(error).toMatchObject({ status: 409, code: "turn_in_progress" });
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});
