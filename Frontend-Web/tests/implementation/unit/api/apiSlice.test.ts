import { configureStore } from "@reduxjs/toolkit";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../src/api/apiSlice";
import { ApiError } from "../../../../src/api/client";
import * as client from "../../../../src/api/client";
import type { GameDocument, PromptProfileCatalog, RunProposal, RunSummary, GameConfiguration } from "../../../../src/api/types";

function buildStore() {
  return configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
}

const sampleRun: RunSummary = {
  id: "11111111-1111-1111-1111-111111111111",
  name: "Die Schatten von Auenfall",
  status: "active",
  current_revision: 12,
  game_role: "owner",
  updated_at: "2026-09-10T00:00:00Z",
};

describe("apiSlice.listRuns", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns the typed run list on success", async () => {
    vi.spyOn(client, "listRuns").mockResolvedValue({ runs: [sampleRun] });
    const store = buildStore();

    const result = await store.dispatch(apiSlice.endpoints.listRuns.initiate());

    expect(result.data).toEqual([sampleRun]);
  });

  it("maps a 401 ApiError to the session_expired code (TASK-030)", async () => {
    vi.spyOn(client, "listRuns").mockRejectedValue(
      new ApiError(401, { error: "unauthorized", detail: "Nicht angemeldet." }),
    );
    const store = buildStore();

    const result = await store.dispatch(apiSlice.endpoints.listRuns.initiate());

    expect(result.error).toEqual({
      status: 401,
      code: "session_expired",
      message: "Nicht angemeldet.",
    });
  });
});

const sampleCatalog: PromptProfileCatalog = {
  package_id: "story.base",
  package_version: "1",
  categories: [
    {
      id: "genre",
      default_option_id: "dark_fantasy",
      options: [
        { id: "dark_fantasy", description: "Bedrohliche Fantasy mit moralischen Grauzonen." },
        { id: "fantasy", description: "Klassische Fantasy." },
      ],
    },
  ],
};

describe("apiSlice.promptProfileCatalog", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns the typed catalog on success", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(sampleCatalog);
    const store = buildStore();

    const result = await store.dispatch(apiSlice.endpoints.promptProfileCatalog.initiate());

    expect(result.data).toEqual(sampleCatalog);
  });

  it("maps a failure into the normalized QueryError shape", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockRejectedValue(
      new ApiError(502, { error: "story_model_unavailable", detail: "Story-Modell nicht erreichbar." }),
    );
    const store = buildStore();

    const result = await store.dispatch(apiSlice.endpoints.promptProfileCatalog.initiate());

    expect(result.error).toEqual({
      status: 502,
      code: "story_model_unavailable",
      message: "Story-Modell nicht erreichbar.",
    });
  });
});

const sampleProposal: RunProposal = {
  proposal_id: "33333333-3333-3333-3333-333333333333",
  continuation: { narration: "Der Regen hatte die Spuren fast fortgespült.", options: [] },
  world: { entities: [], links: [], facts: [], knowledge: [], rules: [], goals: [], scene_location_ids: [] },
  suggested_player_entity_ids: [],
  suggested_title: "Die Schatten von Auenfall",
  main_quest: null,
};

const sampleDocument: GameDocument = {
  schema_version: 1,
  continuation_options: [],
  game_run: {
    id: "22222222-2222-2222-2222-222222222222",
    name: "Die Schatten von Auenfall",
    status: "draft",
    current_revision: 1,
    members: [],
    created_at: "2026-09-10T00:00:00Z",
    updated_at: "2026-09-10T00:00:00Z",
  },
  game_state: {
    run_id: "22222222-2222-2222-2222-222222222222",
    revision: 1,
    configuration: {} as GameConfiguration,
    world: { entities: [], links: [], facts: [], knowledge: [], rules: [], goals: [], scene_location_ids: [] },
    story: { turns: [], summaries: [], current_turn_sequence: 0, initialization: null },
  },
};

describe("apiSlice submit-flow mutations", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("proposeRun returns the typed proposal on success", async () => {
    vi.spyOn(client, "proposeRun").mockResolvedValue(sampleProposal);
    const store = buildStore();

    const result = await store.dispatch(
      apiSlice.endpoints.proposeRun.initiate({
        initial_prompt: "Ein Kurier verschwindet spurlos.",
        control_mode: "player",
        controllable_characters: [{ name: "Elian" }],
      }),
    );

    expect(result.data).toEqual(sampleProposal);
  });

  it("proposeRun maps a 422 invalid_prompt_selection error", async () => {
    vi.spyOn(client, "proposeRun").mockRejectedValue(
      new ApiError(422, {
        error: "invalid_prompt_selection",
        detail: "Ungültige Auswahl für Genre.",
        category: "genre",
        option_id: "space_opera",
      }),
    );
    const store = buildStore();

    const result = await store.dispatch(
      apiSlice.endpoints.proposeRun.initiate({
        initial_prompt: "Ein Kurier verschwindet spurlos.",
        control_mode: "player",
        controllable_characters: [{ name: "Elian" }],
      }),
    );

    expect(result.error).toEqual({
      status: 422,
      code: "invalid_prompt_selection",
      message: "Ungültige Auswahl für Genre.",
    });
  });

  it("confirmRun returns the created draft document", async () => {
    vi.spyOn(client, "confirmRun").mockResolvedValue(sampleDocument);
    const store = buildStore();

    const result = await store.dispatch(
      apiSlice.endpoints.confirmRun.initiate({
        proposal_id: sampleProposal.proposal_id,
        character_decisions: [],
        item_decisions: [],
      }),
    );

    expect(result.data).toEqual(sampleDocument);
  });

  it("startPlaythrough returns the now-active document", async () => {
    vi.spyOn(client, "startPlaythrough").mockResolvedValue({
      ...sampleDocument,
      game_run: { ...sampleDocument.game_run, status: "active" },
    });
    const store = buildStore();

    const result = await store.dispatch(apiSlice.endpoints.startPlaythrough.initiate(sampleDocument.game_run.id));

    expect(result.data?.game_run.status).toBe("active");
  });
});

describe("apiSlice.loadRun / submitTurn / playerInput", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("loadRun returns the typed document", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(sampleDocument);
    const store = buildStore();

    const result = await store.dispatch(apiSlice.endpoints.loadRun.initiate(sampleDocument.game_run.id));

    expect(result.data).toEqual(sampleDocument);
  });

  it("loadRun maps a not-found error into the normalized QueryError shape", async () => {
    vi.spyOn(client, "loadRun").mockRejectedValue(
      new ApiError(404, { error: "not_found", detail: "Geschichte nicht gefunden." }),
    );
    const store = buildStore();

    const result = await store.dispatch(apiSlice.endpoints.loadRun.initiate(sampleDocument.game_run.id));

    expect(result.error).toEqual({ status: 404, code: "not_found", message: "Geschichte nicht gefunden." });
  });

  it("submitTurn answers with the stored input's id", async () => {
    vi.spyOn(client, "submitTurn").mockResolvedValue({ input_id: "in-1", status: "pending" });
    const store = buildStore();

    const result = await store.dispatch(
      apiSlice.endpoints.submitTurn.initiate({
        runId: sampleDocument.game_run.id,
        payload: { player_input: "Ich untersuche die Laterne." },
      }),
    );

    expect(result.data).toEqual({ input_id: "in-1", status: "pending" });
  });

  it("submitTurn maps a turn_in_progress error into the normalized QueryError shape", async () => {
    vi.spyOn(client, "submitTurn").mockRejectedValue(
      new ApiError(409, { error: "turn_in_progress", detail: "Es läuft bereits ein Zug." }),
    );
    const store = buildStore();

    const result = await store.dispatch(
      apiSlice.endpoints.submitTurn.initiate({
        runId: sampleDocument.game_run.id,
        payload: { player_input: "x" },
      }),
    );

    expect(result.error).toEqual({
      status: 409,
      code: "turn_in_progress",
      message: "Es läuft bereits ein Zug.",
    });
  });

  it("playerInput returns the input with its error kind and timeout", async () => {
    const input = {
      input_id: "in-1",
      text: "Ich gehe.",
      status: "failed" as const,
      error: { kind: "model_timeout", message: "Zeitlimit.", timeout_seconds: 600 },
      created_at: "2026-09-10T00:00:00Z",
      result: null,
    };
    vi.spyOn(client, "fetchPlayerInput").mockResolvedValue(input);
    const store = buildStore();

    const result = await store.dispatch(
      apiSlice.endpoints.playerInput.initiate({ runId: sampleDocument.game_run.id, inputId: "in-1" }),
    );

    expect(result.data).toEqual(input);
    expect(client.fetchPlayerInput).toHaveBeenCalledWith(sampleDocument.game_run.id, "in-1");
  });
});

describe("apiSlice goal actions", () => {
  afterEach(() => vi.restoreAllMocks());

  const RUN = sampleRun.id;
  const args = { runId: RUN, goalId: "goal-1", baseRevision: 3 };

  // Each endpoint is named like the client function it calls.
  it.each(["abandonGoal", "reopenGoal", "recheckMainQuest"] as const)("reloads the run after %s", async (name) => {
    const load = vi.spyOn(client, "loadRun").mockResolvedValue({} as GameDocument);
    const action = vi.spyOn(client, name).mockResolvedValue({} as never);
    const store = buildStore();
    const subscription = store.dispatch(apiSlice.endpoints.loadRun.initiate(RUN));
    await subscription;

    await store.dispatch((apiSlice.endpoints[name] as typeof apiSlice.endpoints.abandonGoal).initiate(args));

    expect(action).toHaveBeenCalledWith(RUN, "goal-1", { base_revision: 3 });
    await vi.waitFor(() => expect(load).toHaveBeenCalledTimes(2));
    subscription.unsubscribe();
  });

  it("returns a refusal with its code", async () => {
    vi.spyOn(client, "reopenGoal").mockRejectedValue(
      new ApiError(409, { error: "main_quest_already_open", detail: "offen" }),
    );

    const result = await buildStore().dispatch(apiSlice.endpoints.reopenGoal.initiate(args));

    expect(result).toMatchObject({ error: { code: "main_quest_already_open" } });
  });
});

describe("apiSlice main quest", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  const RUN = "run-1";

  async function loadedRun() {
    const load = vi.spyOn(client, "loadRun").mockResolvedValue({} as GameDocument);
    const store = buildStore();
    await store.dispatch(apiSlice.endpoints.loadRun.initiate(RUN));
    return { store, load };
  }

  it.each([
    ["a proposal leaves the run alone", null, 1],
    ["a refused proposal leaves it too", "story_model_unavailable", 1],
    ["a conflict reloads it", "revision_conflict", 2],
  ])("%s", async (_case, code, loads) => {
    const propose = vi.spyOn(client, "proposeMainQuest");
    if (code) {
      propose.mockRejectedValue(new ApiError(409, { error: code, detail: "nein" }));
    } else {
      propose.mockResolvedValue({ title: "T", description: "D", stages: [] });
    }
    const { store, load } = await loadedRun();

    await store.dispatch(apiSlice.endpoints.proposeMainQuest.initiate({ runId: RUN, baseRevision: 3, rejectedTitles: [] }));
    await Promise.all(store.dispatch(apiSlice.util.getRunningQueriesThunk()));

    expect(load).toHaveBeenCalledTimes(loads);
  });

  it("reloads the run after starting a quest", async () => {
    const quest = { title: "T", description: "D", stages: [{ text: "E", target: 1 }] };
    const start = vi.spyOn(client, "startMainQuest").mockResolvedValue({} as never);
    const { store, load } = await loadedRun();

    await store.dispatch(apiSlice.endpoints.startMainQuest.initiate({ runId: RUN, baseRevision: 3, quest }));
    await Promise.all(store.dispatch(apiSlice.util.getRunningQueriesThunk()));

    expect(start).toHaveBeenCalledWith(RUN, { base_revision: 3, ...quest });
    expect(load).toHaveBeenCalledTimes(2);
  });
});
