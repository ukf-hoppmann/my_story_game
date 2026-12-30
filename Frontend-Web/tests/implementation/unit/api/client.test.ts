import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ApiError,
  checkHealth,
  listRuns,
  fetchPlayerInput,
  fetchSceneImageBlob,
  replayInput,
  submitTurn,
  reportFrontendError,
  abandonGoal,
  reopenGoal,
  recheckMainQuest,
  proposeMainQuest,
  startMainQuest,
} from "../../../../src/api/client";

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

  it("sends the session cookie along with every request", async () => {
    vi.mocked(fetch).mockResolvedValue(jsonResponse(200, { runs: [] }));

    await listRuns();

    const [, init] = vi.mocked(fetch).mock.calls[0];
    expect(init?.credentials).toBe("include");
  });

  it("sends the session cookie along when loading an image", async () => {
    vi.mocked(fetch).mockResolvedValue(new Response("bytes", { status: 200 }));

    await fetchSceneImageBlob("run-1", "image-1");

    const [, init] = vi.mocked(fetch).mock.calls[0];
    expect(init?.credentials).toBe("include");
  });

  it("posts a frontend-tooling-error report to the diagnostics endpoint", async () => {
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
    expect(init?.credentials).toBe("include");
    expect(JSON.parse(init?.body as string)).toEqual({
      source: "wizard.handleCreateProposal",
      message: "Failed to fetch",
      url: "https://story-game.example/wizard",
      user_agent: "test-agent/1.0",
    });
  });
});

describe("submitTurn / fetchPlayerInput", () => {
  const RUN = "run-1";

  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("posts the input and returns the 202 answer without polling", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse(202, { input_id: "in-1", status: "pending" }));

    await expect(submitTurn(RUN, { player_input: "Ich gehe." })).resolves.toEqual({
      input_id: "in-1",
      status: "pending",
    });

    expect(fetch).toHaveBeenCalledTimes(1);
    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(String(url)).toMatch(/\/api\/v1\/runs\/run-1\/turns$/);
    expect(init).toMatchObject({ method: "POST" });
  });

  it("passes a rejected submission (e.g. 409 turn_in_progress) through", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      jsonResponse(409, { error: "turn_in_progress", detail: "Es läuft bereits ein Zug." }),
    );

    const error = await submitTurn(RUN, { player_input: "x" }).catch((caught: unknown) => caught);

    expect(error).toMatchObject({ status: 409, code: "turn_in_progress" });
  });

  it("reads a failed input with its error kind and timeout instead of throwing", async () => {
    const input = {
      input_id: "in-1",
      status: "failed",
      error: { kind: "model_timeout", message: "Zeitlimit.", timeout_seconds: 600 },
      result: null,
    };
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse(200, input));

    await expect(fetchPlayerInput(RUN, "in-1")).resolves.toEqual(input);
    expect(String(vi.mocked(fetch).mock.calls[0][0])).toMatch(/\/api\/v1\/runs\/run-1\/inputs\/in-1$/);
  });
});

describe("replayInput", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("posts the text to the input's replay endpoint and returns the 202 answer", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse(202, { input_id: "in-2", status: "pending" }));

    await expect(replayInput("run-1", "in-1", { player_input: "Anders." })).resolves.toEqual({
      input_id: "in-2",
      status: "pending",
    });

    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(String(url)).toMatch(/\/api\/v1\/runs\/run-1\/inputs\/in-1\/replay$/);
    expect(init).toMatchObject({ method: "POST", body: JSON.stringify({ player_input: "Anders." }) });
  });

  it("passes a rejection (409 rewind_multiplayer) through with its code", async () => {
    vi.mocked(fetch).mockResolvedValueOnce(jsonResponse(409, { error: "rewind_multiplayer", detail: "Mehrere." }));

    const error = await replayInput("run-1", "in-1", {}).catch((caught: unknown) => caught);

    expect(error).toMatchObject({ status: 409, code: "rewind_multiplayer" });
  });
});

describe("client goal actions", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(200, {})));
  });

  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ["abandon", abandonGoal],
    ["reopen", reopenGoal],
    ["check", recheckMainQuest],
  ] as const)("posts „%s“ of a goal with the base revision", async (action, call) => {
    await call("run-1", "goal-1", { base_revision: 7 });

    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(String(url)).toMatch(new RegExp(`/api/v1/runs/run-1/goals/goal-1/${action}$`));
    expect(init?.method).toBe("POST");
    expect(JSON.parse(String(init?.body))).toEqual({ base_revision: 7 });
  });

  it.each([
    ["main-quest/proposals", () => proposeMainQuest("run-1", { base_revision: 7, rejected_titles: ["Alt"] }), { base_revision: 7, rejected_titles: ["Alt"] }],
    [
      "main-quest",
      () => startMainQuest("run-1", { base_revision: 7, title: "T", description: "D", stages: [{ text: "E", target: 2 }] }),
      { base_revision: 7, title: "T", description: "D", stages: [{ text: "E", target: 2 }] },
    ],
  ] as const)("posts to „%s“ of a run", async (path, call, body) => {
    await call();

    const [url, init] = vi.mocked(fetch).mock.calls[0];
    expect(String(url)).toMatch(new RegExp(`/api/v1/runs/run-1/${path}$`));
    expect(init?.method).toBe("POST");
    expect(JSON.parse(String(init?.body))).toEqual(body);
  });
});
