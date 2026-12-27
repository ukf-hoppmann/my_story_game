import { configureStore } from "@reduxjs/toolkit";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import { ApiError } from "../../../../../src/api/client";
import * as client from "../../../../../src/api/client";
import type { GameConfiguration, GameDocument, PromptProfileCatalog } from "../../../../../src/api/types";
import { Play } from "../../../../../src/routes/Play/Play";

const RUN_ID = "11111111-1111-1111-1111-111111111111";

const OPTIONS: Record<string, string[]> = {
  genre: ["fantasy", "dark_fantasy"],
  tone: ["balanced", "dark"],
  content_profile: ["teen", "mature"],
  perspective: ["third_person_limited", "first_person"],
  player_agency: ["strict", "guided"],
  prose_style: ["balanced", "concise", "descriptive"],
  pacing: ["balanced", "fast", "slow"],
  length: ["short", "standard", "long"],
  consequence: ["balanced", "harsh", "forgiving"],
  challenge: ["balanced", "demanding", "narrative"],
};

const CATALOG: PromptProfileCatalog = {
  package_id: "story.base",
  package_version: "1",
  categories: Object.entries(OPTIONS).map(([id, ids]) => ({
    id,
    default_option_id: ids[0],
    options: ids.map((option) => ({ id: option, description: option })),
  })),
};

function configuration(profile: Partial<GameConfiguration["prompt_profile"]> = {}): GameConfiguration {
  return {
    language: "de",
    prompt_profile: {
      genre: "fantasy",
      tone: null,
      prose_style: "balanced",
      perspective: "third_person_limited",
      pacing: "balanced",
      length: "standard",
      control_mode: "player",
      player_agency: "strict",
      consequence: "balanced",
      challenge: "balanced",
      content_profile: "teen",
      ...profile,
    },
    narrative_boundaries: [],
    prompt_package_id: "story.base",
    prompt_package_version: "1",
    quests_enabled: true,
  };
}

function document(
  config: GameConfiguration = configuration(),
  overrides: Partial<GameDocument> = {},
): GameDocument {
  return {
    schema_version: 1,
    continuation_options: [],
    game_run: {
      id: RUN_ID,
      name: "Auenfall",
      status: "active",
      current_revision: 3,
      members: [],
      created_at: "2026-09-10T00:00:00Z",
      updated_at: "2026-09-10T00:00:00Z",
    },
    game_state: {
      run_id: RUN_ID,
      revision: 3,
      configuration: config,
      world: { entities: [], links: [], facts: [], knowledge: [], rules: [], goals: [], scene_location_ids: [] },
      story: { turns: [], summaries: [], current_turn_sequence: 0, initialization: null },
    },
    ...overrides,
  };
}

async function openSettings() {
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
  await userEvent.click(await screen.findByRole("button", { name: "Story-Einstellungen" }));
  await screen.findByRole("button", { name: /Schnell & Intensiv/ });
}

const apply = () => screen.getByRole("button", { name: "Übernehmen" });
const chip = (name: string) => screen.getByRole("button", { name });

beforeEach(() => {
  vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(CATALOG);
  vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: false, turn_window: null });
  vi.spyOn(client, "fetchWorldTrackingStatus").mockResolvedValue({ enabled: true });
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("Story settings of a running game", () => {
  it("saves a preset for this run only when applied", async () => {
    const changed = configuration({ prose_style: "concise", pacing: "fast", length: "short", consequence: "harsh", challenge: "demanding" });
    vi.spyOn(client, "loadRun").mockResolvedValueOnce(document()).mockResolvedValue(document(changed));
    const update = vi.spyOn(client, "updateConfiguration").mockResolvedValue(document(changed).game_state);
    await openSettings();
    expect(apply()).toBeDisabled();

    await userEvent.click(screen.getByRole("button", { name: /Schnell & Intensiv/ }));
    expect(update).not.toHaveBeenCalled();
    await userEvent.click(apply());

    expect(update).toHaveBeenCalledWith(RUN_ID, {
      base_revision: 3,
      language: "de",
      prompt_profile: {
        genre: "fantasy",
        prose_style: "concise",
        perspective: "third_person_limited",
        pacing: "fast",
        length: "short",
        player_agency: "strict",
        consequence: "harsh",
        challenge: "demanding",
        content_profile: "teen",
      },
      quests_enabled: true,
    });
    expect(await screen.findByText("Übernommen, gilt ab dem nächsten Abschnitt.")).toBeInTheDocument();
    expect(apply()).toBeDisabled();
  });

  it("changes single values from the collapsed own combination and discards them", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document());
    await openSettings();
    expect(screen.queryByRole("button", { name: "Long" })).not.toBeInTheDocument();

    await userEvent.click(chip("Eigene Kombination wählen"));
    await userEvent.click(chip("Long"));
    expect(chip("Long")).toHaveAttribute("aria-pressed", "true");
    await userEvent.click(chip("Verwerfen"));

    expect(chip("Standard")).toHaveAttribute("aria-pressed", "true");
    expect(apply()).toBeDisabled();
  });

  it("switches quests off with „Übernehmen“", async () => {
    const off = { ...configuration(), quests_enabled: false };
    vi.spyOn(client, "loadRun").mockResolvedValueOnce(document()).mockResolvedValue(document(off));
    const update = vi.spyOn(client, "updateConfiguration").mockResolvedValue(document(off).game_state);
    await openSettings();
    const quests = screen.getByRole("checkbox", { name: "Quests" });
    expect(quests).toBeChecked();
    expect(quests).toHaveAccessibleDescription(
      "Deine Geschichte bekommt eine Hauptquest. Schalte sie aus, wenn du lieber ohne Ziel spielst.",
    );

    await userEvent.click(quests);
    expect(screen.getByText("Nicht übernommene Änderungen.")).toBeInTheDocument();
    expect(update).not.toHaveBeenCalled();
    await userEvent.click(apply());

    expect(update).toHaveBeenCalledWith(RUN_ID, expect.objectContaining({ quests_enabled: false }));
    expect(await screen.findByText("Übernommen, gilt ab dem nächsten Abschnitt.")).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: "Quests" })).not.toBeChecked();
    expect(apply()).toBeDisabled();
  });

  it("discards a changed quests switch", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document());
    await openSettings();

    await userEvent.click(screen.getByRole("checkbox", { name: "Quests" }));
    await userEvent.click(chip("Verwerfen"));

    expect(screen.getByRole("checkbox", { name: "Quests" })).toBeChecked();
    expect(apply()).toBeDisabled();
  });

  it("cannot apply while a turn is being narrated", async () => {
    const pending = { input_id: "in-1", text: "Weiter.", status: "pending" as const, error: null, created_at: "2026-09-10T00:00:00Z" };
    vi.spyOn(client, "loadRun").mockResolvedValue(document(configuration(), { open_input: pending }));
    vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...pending, result: null });
    await openSettings();

    await userEvent.click(chip("Dark Fantasy"));

    expect(apply()).toBeDisabled();
    expect(screen.getByText(/Während erzählt wird/)).toBeInTheDocument();
  });

  it("hides the player agency in director mode", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document(configuration({ control_mode: "director" })));
    await openSettings();

    expect(screen.queryByRole("button", { name: "Guided" })).not.toBeInTheDocument();
  });

  it("keeps the choice and shows why when saving is refused", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(document());
    vi.spyOn(client, "updateConfiguration").mockRejectedValue(
      new ApiError(409, { error: "revision_conflict", detail: "alt" }),
    );
    await openSettings();

    await userEvent.click(chip("Dark"));
    await userEvent.click(apply());

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(/inzwischen geändert/));
    expect(chip("Dark")).toHaveAttribute("aria-pressed", "true");
  });
});
