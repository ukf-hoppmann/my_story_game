import { configureStore } from "@reduxjs/toolkit";
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import { ApiError } from "../../../../../src/api/client";
import * as client from "../../../../../src/api/client";
import type { GameDocument, Goal } from "../../../../../src/api/types";
import { Play } from "../../../../../src/routes/Play/Play";

const RUN_ID = "11111111-1111-1111-1111-111111111111";

function goal(patch: Partial<Goal> = {}): Goal {
  return {
    id: "g1",
    kind: "main",
    title: "Den Kurier finden",
    description: "Finde ihn und bring die Botschaft zurück.",
    status: "open",
    owner_entity_ids: [],
    started_at: null,
    ended_at: null,
    stages: [{ text: "Den Kurier finden", target: 1, entries: [] }],
    ...patch,
  };
}

function document(
  { goals = [goal()], revision = 3, quests = true, overrides = {} }: {
    goals?: Goal[];
    revision?: number;
    quests?: boolean;
    overrides?: Partial<GameDocument>;
  } = {},
): GameDocument {
  return {
    schema_version: 1,
    continuation_options: [],
    game_run: {
      id: RUN_ID,
      name: "Auenfall",
      status: "active",
      current_revision: revision,
      members: [],
      created_at: "2026-09-10T00:00:00Z",
      updated_at: "2026-09-10T00:00:00Z",
    },
    game_state: {
      run_id: RUN_ID,
      revision,
      configuration: {
        language: "de",
        prompt_profile: {
          genre: "fantasy",
          prose_style: "balanced",
          perspective: "third_person_limited",
          pacing: "balanced",
          length: "standard",
          control_mode: "player",
          player_agency: "strict",
          consequence: "balanced",
          challenge: "balanced",
          content_profile: "teen",
        },
        narrative_boundaries: [],
        prompt_package_id: "story.base",
        prompt_package_version: "1",
        quests_enabled: quests,
      },
      world: { entities: [], links: [], facts: [], knowledge: [], rules: [], goals, scene_location_ids: [] },
      story: { turns: [], summaries: [], current_turn_sequence: 2, initialization: null },
    },
    ...overrides,
  };
}

function renderPlay() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  const router = createMemoryRouter([{ path: "/stories/:runId", element: <Play /> }], {
    initialEntries: [`/stories/${RUN_ID}`],
  });
  render(
    <Provider store={store}>
      <RouterProvider router={router} />
    </Provider>,
  );
  return store;
}


const ENDED = goal({ status: "completed", ended_at: 2 });
const QUEST = { title: "Den Turm besteigen", description: "Steig nach oben.", stages: [{ text: "Oben stehen", target: 1 }] };
const INPUT_ID = "33333333-3333-3333-3333-333333333333";
const START = "Neue Hauptquest starten";
const CARD = "Hauptquest erledigt: Den Kurier finden";

const button = (name: string) => screen.getByRole("button", { name });
const card = () => screen.queryByRole("heading", { name: /^Hauptquest (erledigt|gescheitert):/ });

const openInput = (status: "pending" | "failed") => ({
  input_id: INPUT_ID,
  text: "Ich raste.",
  status,
  error: status === "failed" ? { kind: "model_failure", message: "weg", timeout_seconds: null } : null,
  created_at: "2026-09-10T00:00:00Z",
});

/** A run whose latest turn is number 2, as `document` counts. */
function loads(doc: GameDocument) {
  return vi.spyOn(client, "loadRun").mockResolvedValue(doc);
}

async function openStory(doc = document({ goals: [ENDED] })) {
  const load = loads(doc);
  const store = renderPlay();
  await screen.findByRole("button", { name: "Geschichte" });
  await screen.findByText("Auenfall", { selector: "h1" });
  return { load, store };
}

async function reload(store: ReturnType<typeof renderPlay>) {
  await act(async () => {
    store.dispatch(apiSlice.util.invalidateTags(["Run"]));
  });
}

beforeEach(() => {
  vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: false, turn_window: null });
  vi.spyOn(client, "fetchWorldTrackingStatus").mockResolvedValue({ enabled: true });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  localStorage.clear();
});

describe("A new main quest on the play screen", () => {
  it.each(["completed", "failed"] as const)("shows the card below the story after a %s quest", async (status) => {
    await openStory(document({ goals: [goal({ status, ended_at: 2 })] }));

    expect(card()).toHaveTextContent("Den Kurier finden");
    expect(button(START)).toBeEnabled();

    await userEvent.click(button("Chat-Ansicht"));
    expect(card()).toBeInTheDocument();
  });

  it.each([
    ["after giving up", document({ goals: [goal({ status: "abandoned", ended_at: 2 })] })],
    ["for an end of an earlier turn", document({ goals: [goal({ status: "completed", ended_at: 1 })] })],
    ["without quests", document({ goals: [ENDED], quests: false })],
    ["while a turn runs", document({ goals: [ENDED], overrides: { open_input: openInput("pending") } })],
  ])("shows no card %s", async (_case, doc) => {
    vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...openInput("pending"), result: null });
    await openStory(doc);

    expect(card()).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: START })).not.toBeInTheDocument();
  });

  it("keeps the card when the next turn failed, and drops it after a finished one", async () => {
    const { load, store } = await openStory(
      document({ goals: [ENDED], overrides: { open_input: openInput("failed") } }),
    );
    expect(card()).toHaveTextContent(CARD.replace("Hauptquest erledigt: ", ""));

    const next = document({ goals: [ENDED], revision: 4 });
    next.game_state.story.current_turn_sequence = 3;
    load.mockResolvedValue(next);
    await reload(store);

    await waitFor(() => expect(card()).not.toBeInTheDocument());
  });

  it("changes the proposal, asks for another, keeps it over the tabs and starts it", async () => {
    const propose = vi
      .spyOn(client, "proposeMainQuest")
      .mockResolvedValueOnce(QUEST)
      .mockResolvedValue({ ...QUEST, title: "Den Keller räumen" });
    const started = document({ goals: [ENDED, goal({ id: "g2", title: "Meine Quest", started_at: 2 })], revision: 4 });
    const { load } = await openStory();
    const start = vi.spyOn(client, "startMainQuest").mockImplementation(async () => {
      load.mockResolvedValue(started);
      return started.game_state;
    });

    await userEvent.click(button(START));
    expect(await screen.findByLabelText("Titel")).toHaveValue("Den Turm besteigen");
    await userEvent.click(button("Anderer Vorschlag"));
    await waitFor(() => expect(screen.getByLabelText("Titel")).toHaveValue("Den Keller räumen"));
    expect(propose).toHaveBeenLastCalledWith(RUN_ID, {
      base_revision: 3,
      rejected_titles: ["Den Turm besteigen"],
    });
    await userEvent.clear(screen.getByLabelText("Titel"));
    expect(button("Starten")).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Titel"), "Meine Quest");

    await userEvent.click(button("Ziele"));
    expect(screen.getByLabelText("Titel")).toHaveValue("Meine Quest");
    await userEvent.click(button("Geschichte"));
    await userEvent.click(button("Starten"));

    expect(start).toHaveBeenCalledWith(RUN_ID, { base_revision: 3, ...QUEST, title: "Meine Quest" });
    await waitFor(() => expect(card()).not.toBeInTheDocument());
    await userEvent.click(button("Ziele"));
    expect(screen.getByRole("heading", { name: "Meine Quest" })).toBeInTheDocument();
    expect(screen.queryByLabelText("Titel")).not.toBeInTheDocument();
  });

  it("starts from „Ziele“ without an ended quest and can be cancelled", async () => {
    vi.spyOn(client, "proposeMainQuest").mockResolvedValue(QUEST);
    await openStory(document({ goals: [] }));
    expect(card()).not.toBeInTheDocument();
    await userEvent.click(button("Ziele"));

    await userEvent.click(button(START));
    await userEvent.click(await screen.findByRole("button", { name: "Abbrechen" }));

    expect(screen.queryByLabelText("Titel")).not.toBeInTheDocument();
    expect(button(START)).toBeEnabled();
  });

  it.each([
    ["turn_in_progress", 409],
    ["revision_conflict", 409],
    ["quests_disabled", 409],
    ["main_quest_already_open", 409],
    ["world_tracking_disabled", 409],
    ["story_model_unavailable", 502],
  ])("shows the refusal %s at the block", async (code, status) => {
    vi.spyOn(client, "proposeMainQuest").mockRejectedValue(new ApiError(status, { error: code, detail: "roh" }));
    const { load } = await openStory();
    const before = load.mock.calls.length;

    await userEvent.click(button(START));

    const alert = await screen.findByRole("alert");
    expect(alert).not.toHaveTextContent("roh");
    expect(load.mock.calls.length > before).toBe(code === "revision_conflict");
  });
});
