import { configureStore } from "@reduxjs/toolkit";
import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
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
});
