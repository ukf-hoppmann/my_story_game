import { configureStore } from "@reduxjs/toolkit";
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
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

async function openGoals() {
  const store = renderPlay();
  await userEvent.click(await screen.findByRole("button", { name: "Ziele" }));
  return store;
}

const button = (name: string) => screen.getByRole("button", { name });
const openQuest = () => screen.getByRole("region", { name: "Hauptquest" });

beforeEach(() => {
  vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: false, turn_window: null });
  vi.spyOn(client, "fetchWorldTrackingStatus").mockResolvedValue({ enabled: true });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("Page „Ziele“ of a running game", () => {
  it("opens from the navigation and takes the whole width", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document());
    await openGoals();

    expect(openQuest()).toHaveTextContent("Den Kurier finden");
    expect(screen.queryByPlaceholderText("Was tust du?")).not.toBeInTheDocument();
    expect(screen.queryByText("Weltwissen")).not.toBeInTheDocument();
  });

  it("returns to the story when quests are switched off meanwhile, and stays there", async () => {
    const load = vi.spyOn(client, "loadRun").mockResolvedValue(document());
    const store = await openGoals();

    load.mockResolvedValue(document({ quests: false }));
    await act(async () => {
      store.dispatch(apiSlice.util.invalidateTags(["Run"]));
    });

    expect(await screen.findByPlaceholderText("Was tust du?")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Ziele" })).not.toBeInTheDocument();

    load.mockResolvedValue(document());
    await act(async () => {
      store.dispatch(apiSlice.util.invalidateTags(["Run"]));
    });
    await screen.findByRole("button", { name: "Ziele" });
    expect(screen.getByPlaceholderText("Was tust du?")).toBeInTheDocument();
  });

  it("checks a quest that stays open", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document());
    const check = vi
      .spyOn(client, "recheckMainQuest")
      .mockResolvedValue({ outcome: "open", quote: null, counted: [], game_state: document().game_state });
    await openGoals();

    await userEvent.click(button("Noch mal prüfen"));

    expect(check).toHaveBeenCalledWith(RUN_ID, "g1", { base_revision: 3 });
    expect(await within(openQuest()).findByRole("status")).toHaveTextContent("Nichts Neues. Die Quest ist noch offen.");
  });

  it("keeps a running check over a change of the tab and moves the ended quest with its passage", async () => {
    const done = document({ goals: [goal({ status: "completed", ended_at: 2 })], revision: 4 });
    const load = vi.spyOn(client, "loadRun").mockResolvedValue(document());
    let answer!: () => void;
    vi.spyOn(client, "recheckMainQuest").mockReturnValue(
      new Promise((resolve) => {
        answer = () => resolve({ outcome: "completed", quote: "Da steht der Kurier.", counted: [], game_state: done.game_state });
      }),
    );
    await openGoals();

    await userEvent.click(button("Noch mal prüfen"));
    await userEvent.click(button("Geschichte"));
    await userEvent.click(button("Ziele"));
    expect(button("Wird geprüft …")).toBeDisabled();

    load.mockResolvedValue(done);
    await act(async () => answer());

    const ended = await screen.findByRole("region", { name: "Beendet" });
    expect(within(ended).getByRole("status")).toHaveTextContent("Die Quest ist erledigt.");
    expect(ended).toHaveTextContent("„Da steht der Kurier.“");
    expect(ended).toHaveTextContent("Eröffnung bis Zug 2");
    expect(openQuest()).toHaveTextContent("Mit dem nächsten Zug bekommst du eine neue Hauptquest.");
  });

  it("gives up a quest and reopens it", async () => {
    const given = document({ goals: [goal({ status: "abandoned", ended_at: 2 })], revision: 4 });
    const again = document({ revision: 5 });
    const load = vi.spyOn(client, "loadRun").mockResolvedValue(document());
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const abandon = vi.spyOn(client, "abandonGoal").mockImplementation(async () => {
      load.mockResolvedValue(given);
      return given.game_state;
    });
    const reopen = vi.spyOn(client, "reopenGoal").mockImplementation(async () => {
      load.mockResolvedValue(again);
      return again.game_state;
    });
    await openGoals();

    await userEvent.click(button("Aufgeben"));
    const ended = await screen.findByRole("region", { name: "Beendet" });
    expect(ended).toHaveTextContent("Aufgegeben");
    expect(abandon).toHaveBeenCalledWith(RUN_ID, "g1", { base_revision: 3 });

    await userEvent.click(button("Wieder öffnen"));
    await waitFor(() => expect(screen.queryByRole("region", { name: "Beendet" })).not.toBeInTheDocument());
    expect(openQuest()).toHaveTextContent("Den Kurier finden");
    expect(reopen).toHaveBeenCalledWith(RUN_ID, "g1", { base_revision: 4 });
  });

  it("is locked while a turn is narrated", async () => {
    const pending = { input_id: "in-1", text: "Weiter.", status: "pending" as const, error: null, created_at: "2026-09-10T00:00:00Z" };
    vi.spyOn(client, "loadRun").mockResolvedValue(document({ overrides: { open_input: pending } }));
    vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...pending, result: null });
    await openGoals();

    expect(button("Noch mal prüfen")).toBeDisabled();
    expect(button("Aufgeben")).toBeDisabled();
    expect(screen.getByText("Während erzählt wird, ist hier alles gesperrt.")).toBeInTheDocument();
  });

  it("explains a refusal and reloads the game after a revision conflict", async () => {
    const load = vi.spyOn(client, "loadRun").mockResolvedValue(document());
    vi.spyOn(client, "recheckMainQuest").mockRejectedValue(
      new ApiError(409, { error: "revision_conflict", detail: "alt" }),
    );
    await openGoals();

    await userEvent.click(button("Noch mal prüfen"));

    expect(await screen.findByRole("alert")).toHaveTextContent("Das Spiel wurde inzwischen geändert.");
    await waitFor(() => expect(load).toHaveBeenCalledTimes(2));
  });

  it("has no tab „Ziele“ without quests", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document({ quests: false }));
    renderPlay();

    await screen.findByPlaceholderText("Was tust du?");
    expect(screen.queryByRole("button", { name: "Ziele" })).not.toBeInTheDocument();
  });
});

describe("Stages on the page „Ziele“", () => {
  const counting = goal({
    stages: [{ text: "Aufträge", target: 3, entries: [{ name: "Zaun", counted_at: 1 }] }],
  });

  it("removes a counted entry and saves changed stages against the shown revision", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document({ goals: [counting] }));
    const remove = vi.spyOn(client, "removeGoalEntry").mockResolvedValue(document().game_state);
    const change = vi.spyOn(client, "changeGoalStages").mockResolvedValue(document().game_state);
    await openGoals();

    await userEvent.click(button("„Zaun“ zählt nicht"));
    expect(remove).toHaveBeenCalledWith(RUN_ID, "g1", 0, 0, { base_revision: 3 });

    await userEvent.click(button("Etappen ändern"));
    await userEvent.click(button("Speichern"));
    expect(change).toHaveBeenCalledWith(RUN_ID, "g1", {
      base_revision: 3,
      stages: [{ text: "Aufträge", target: 3, keeps: 0 }],
    });
  });

  it("says why a change was refused and keeps the form", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document({ goals: [counting] }));
    vi.spyOn(client, "changeGoalStages").mockRejectedValue(
      new ApiError(409, { error: "goal_stages_complete", detail: "backend detail" }),
    );
    await openGoals();

    await userEvent.click(button("Etappen ändern"));
    await userEvent.click(button("Speichern"));

    expect(await within(openQuest()).findByRole("alert")).toHaveTextContent("Damit wäre die Quest erledigt.");
    expect(button("Speichern")).toBeInTheDocument();
  });
});
