import { configureStore } from "@reduxjs/toolkit";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import { ApiError } from "../../../../../src/api/client";
import * as client from "../../../../../src/api/client";
import type {
  GameConfiguration,
  GameDocument,
  SceneImage,
  SceneImageCapabilities,
  WorldState,
} from "../../../../../src/api/types";
import { Play } from "../../../../../src/routes/Play/Play";

function buildStore() {
  return configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
}

function renderPlay(runId = "11111111-1111-1111-1111-111111111111") {
  const router = createMemoryRouter(
    [
      { path: "/stories/:runId", element: <Play /> },
      { path: "/stories/:runId/other", element: <div>Other-Route</div> },
    ],
    { initialEntries: [`/stories/${runId}`] },
  );
  render(
    <Provider store={buildStore()}>
      <RouterProvider router={router} />
    </Provider>,
  );
}

const RUN_ID = "11111111-1111-1111-1111-111111111111";

const CAPABILITIES_DISABLED: SceneImageCapabilities = {
  enabled: false,
  turn_window: null,
};

function buildDocument(
  overrides: Partial<GameDocument["game_run"]> = {},
  world: Partial<WorldState> = {},
): GameDocument {
  return {
    schema_version: 1,
    continuation_options: [],
    game_run: {
      id: RUN_ID,
      name: "Die Schatten von Auenfall",
      status: "active",
      current_revision: 3,
      members: [],
      created_at: "2026-09-10T00:00:00Z",
      updated_at: "2026-09-10T00:00:00Z",
      ...overrides,
    },
    game_state: {
      run_id: RUN_ID,
      revision: 3,
      configuration: {} as GameConfiguration,
      world: {
        entities: [],
        links: [],
        facts: [],
        knowledge: [],
        rules: [],
        goals: [],
        scene_location_ids: [],
        ...world,
      },
      story: {
        turns: [
          {
            id: "turn-1",
            sequence: 1,
            player_input: "Ich untersuche die Laterne.",
            narration: "Unter der Laterne glitzert ein silberner Faden.",
            based_on_revision: 2,
            resulting_revision: 3,
            completed_at: "2026-09-10T00:00:00Z",
          },
        ],
        summaries: [],
        current_turn_sequence: 1,
        initialization: {
          prompt: "Ein Kurier verschwindet spurlos.",
          narration: "Der Regen hatte die Spuren fast fortgespült.",
          completed_at: "2026-09-09T00:00:00Z",
        },
      },
    },
  };
}

const INPUT_ID = "in-1";
const TIMESTAMP = "2026-09-10T00:00:00Z";

function openInput(
  status: "pending" | "failed",
  error: { kind: string; message: string; timeout_seconds: number | null } | null = null,
  text = "Ich spreche mit Bran.",
) {
  return { input_id: INPUT_ID, text, status, error, created_at: TIMESTAMP };
}

function doneInput(options: string[] = [], text = "Ich spreche mit Bran.") {
  return {
    input_id: INPUT_ID,
    text,
    status: "done" as const,
    error: null,
    created_at: TIMESTAMP,
    result: {
      state: buildDocument().game_state,
      continuation: { narration: "Bran nickt.", options },
      proposed_change_count: 1,
      summary_failed: false,
      summary_failure_message: null,
    },
  };
}

function buildDocumentWithTurn(options: string[] = []): GameDocument {
  const document = buildDocument();
  document.continuation_options = options;
  document.game_state.story.turns.push({
    id: "turn-2",
    sequence: 2,
    player_input: "Ich spreche mit Bran.",
    narration: "Bran nickt langsam.",
    based_on_revision: 3,
    resulting_revision: 4,
    completed_at: TIMESTAMP,
    input_id: INPUT_ID,
  });
  document.game_state.story.current_turn_sequence = 2;
  return document;
}

/** Submits "Ich spreche mit Bran." the way a player does. */
async function submitSpeech(user: ReturnType<typeof userEvent.setup> = userEvent.setup()) {
  const field = await screen.findByPlaceholderText("Was tust du?");
  await user.type(field, "Ich spreche mit Bran.");
  await user.click(screen.getByRole("button", { name: /Handlung ausführen/ }));
  return field;
}

describe("Play", () => {
  beforeEach(() => {
    localStorage.clear();
    // The scene-image controls ask the backend whether the feature is on;
    // every test here runs with it off unless it says otherwise.
    vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue(CAPABILITIES_DISABLED);
    vi.spyOn(client, "fetchWorldTrackingStatus").mockResolvedValue({ enabled: true });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows a loading state while the run is fetched", () => {
    vi.spyOn(client, "loadRun").mockReturnValue(new Promise(() => {}));
    renderPlay();

    expect(screen.getByText("Lade Geschichte …")).toBeInTheDocument();
  });

  it("shows the backend's own message in the error banner when the run fails to load", async () => {
    vi.spyOn(client, "loadRun").mockRejectedValue(
      new ApiError(404, { error: "not_found", detail: "Nicht gefunden." }),
    );
    renderPlay();

    expect(await screen.findByText("Fehler: Nicht gefunden.")).toBeInTheDocument();
  });

  it("shows the initialization narration and turn history for an active run", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
    renderPlay();

    expect(await screen.findByText("Der Regen hatte die Spuren fast fortgespült.")).toBeInTheDocument();
    expect(screen.getByText("Du: Ich untersuche die Laterne.")).toBeInTheDocument();
    expect(screen.getByText("Unter der Laterne glitzert ein silberner Faden.")).toBeInTheDocument();
    expect(screen.getByText("Zug 1")).toBeInTheDocument();
  });

  it("tells the player when world tracking is switched off", async () => {
    vi.spyOn(client, "fetchWorldTrackingStatus").mockResolvedValue({ enabled: false });
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
    renderPlay();

    expect(await screen.findByText(/Welt-Tracking ist deaktiviert/)).toBeInTheDocument();
  });

  it("shows no world-tracking notice while tracking is on", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
    renderPlay();

    await screen.findByText("Der Regen hatte die Spuren fast fortgespült.");
    expect(screen.queryByText(/Welt-Tracking ist deaktiviert/)).not.toBeInTheDocument();
  });

  it("opens the world view from the rail in place of story and sidebar", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(
      buildDocument(
        {},
        {
          entities: [
            {
              id: "char-1",
              kind: "character",
              label: "Bran",
              description: "Wirkt besorgt.",
              actor: { role: "npc" },
              conditions: [],
              aliases: [],
            },
          ],
        },
      ),
    );
    renderPlay();
    await screen.findByText("Der Regen hatte die Spuren fast fortgespült.");

    await userEvent.click(screen.getByRole("button", { name: "Welt" }));

    expect(screen.getByRole("heading", { level: 2, name: "Bran" })).toBeInTheDocument();
    expect(screen.queryByText("Der Regen hatte die Spuren fast fortgespült.")).not.toBeInTheDocument();
    expect(screen.queryByText("Gerade keine Hauptquest. Unter „Ziele“ kannst du eine starten.")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Geschichte" }));
    expect(screen.getByText("Der Regen hatte die Spuren fast fortgespült.")).toBeInTheDocument();
  });

  it("shows a scene-art placeholder above the story feed for an active run", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
    renderPlay();

    expect(await screen.findByText("Platzhalter · Szenenbild folgt")).toBeInTheDocument();
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });

  it("renders every summary segment in order under the Chronik tab, not just the last one", async () => {
    const document = buildDocument();
    document.game_state.story.summaries = [
      { from_sequence: 1, through_sequence: 1, text: "Erster Absatz der Chronik.", based_on_revision: 2 },
      { from_sequence: 2, through_sequence: 2, text: "Zweiter Absatz der Chronik.", based_on_revision: 3 },
    ];
    vi.spyOn(client, "loadRun").mockResolvedValue(document);
    renderPlay();
    await screen.findByText("Der Regen hatte die Spuren fast fortgespült.");

    await userEvent.click(screen.getByText("Chronik"));

    expect(screen.getByText("Erster Absatz der Chronik.")).toBeInTheDocument();
    expect(screen.getByText("Zweiter Absatz der Chronik.")).toBeInTheDocument();
  });

  it("shows the sidebar panels once the run has loaded", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(
      buildDocument(
        {},
        {
          goals: [
            {
              id: "goal-1",
              kind: "main",
              title: "Finde den verschwundenen Kurier",
              description: "Die Spur beginnt am Marktplatz.",
              status: "open",
              owner_entity_ids: [],
              started_at: null,
              ended_at: null,
              stages: [{ text: "Finde den verschwundenen Kurier", target: 1, entries: [] }],
            },
          ],
          facts: [
            {
              id: "fact-1",
              statement: "Das Nordtor wird bei Einbruch der Nacht verriegelt.",
              visibility: { scope: "public", actor_id: null },
              subject_id: null,
            },
          ],
          entities: [
            {
              id: "char-1",
              kind: "character",
              label: "Bran",
              description: "Wirkt besorgt, sagt aber wenig.",
              actor: { role: "npc" },
              conditions: [],
              aliases: [],
            },
          ],
        },
      ),
    );
    renderPlay();

    expect(await screen.findByText("Finde den verschwundenen Kurier")).toBeInTheDocument();
    expect(screen.getByText("Das Nordtor wird bei Einbruch der Nacht verriegelt.")).toBeInTheDocument();
    expect(screen.getByText("Bran")).toBeInTheDocument();
  });

  it("hides the goals panel and „Ziele“ in the navigation for a game without quests", async () => {
    const document = buildDocument();
    document.game_state.configuration = { quests_enabled: false } as GameConfiguration;
    vi.spyOn(client, "loadRun").mockResolvedValue(document);
    renderPlay();

    expect(await screen.findByRole("heading", { name: "Die Schatten von Auenfall" })).toBeInTheDocument();
    expect(screen.queryByText("Ziele")).not.toBeInTheDocument();
    expect(screen.queryByText("Gerade keine Hauptquest. Unter „Ziele“ kannst du eine starten.")).not.toBeInTheDocument();
    expect(screen.getByText("Weltwissen")).toBeInTheDocument();
  });

  it("shows a draft banner with a start-playthrough CTA for a non-active run, navigating on success", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument({ status: "draft" }));
    vi.spyOn(client, "startPlaythrough").mockResolvedValue(
      buildDocument({ id: "22222222-2222-2222-2222-222222222222", status: "active" }),
    );
    renderPlay();

    await userEvent.click(await screen.findByRole("button", { name: "Spiel starten" }));

    expect(await screen.findByText("Die Schatten von Auenfall")).toBeInTheDocument();
  });

  it("grows the action field with its content", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
    renderPlay();
    const input = await screen.findByPlaceholderText("Was tust du?");
    expect(input.tagName).toBe("TEXTAREA");

    vi.spyOn(input as HTMLTextAreaElement, "scrollHeight", "get").mockReturnValue(120);
    await userEvent.type(input, "Ein langer Text");

    expect((input as HTMLTextAreaElement).style.height).toBe("120px");
  });

  it("has the fitting height again when the action field comes back (TASK-127)", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
    vi.spyOn(HTMLTextAreaElement.prototype, "scrollHeight", "get").mockImplementation(function (
      this: HTMLTextAreaElement,
    ) {
      return this.value.split("\n").length * 20;
    });
    renderPlay();
    await userEvent.type(await screen.findByPlaceholderText("Was tust du?"), "eins{Shift>}{Enter}{/Shift}zwei");

    await userEvent.click(screen.getByRole("button", { name: "Welt" }));
    await userEvent.click(screen.getByRole("button", { name: "Geschichte" }));

    const input = screen.getByPlaceholderText<HTMLTextAreaElement>("Was tust du?");
    expect(input.value).toBe("eins\nzwei");
    expect(input.style.height).toBe("40px");
  });

  it("hides continuation chips until a turn has been played (TASK-034)", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
    renderPlay();

    await screen.findByPlaceholderText("Was tust du?");
    expect(document.querySelector(".play-continuation-chips")).toBeNull();
    expect(screen.queryByRole("button", { name: /Vorschläge/ })).not.toBeInTheDocument();
  });

  it("shows the stored continuation chips of a freshly loaded run (TASK-073)", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocumentWithTurn(["Weitergehen", "Rasten"]));
    renderPlay();

    expect(await screen.findByRole("button", { name: "Weitergehen" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Rasten" })).toBeInTheDocument();
  });

  it("folds the continuation options away and remembers that", async () => {
    vi.spyOn(client, "loadRun").mockResolvedValue(buildDocumentWithTurn(["Weitergehen", "Rasten"]));
    renderPlay();

    const toggle = await screen.findByRole("button", { name: "Vorschläge (2)" });
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    await userEvent.click(toggle);

    expect(toggle).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("button", { name: "Weitergehen" })).not.toBeInTheDocument();

    cleanup();
    renderPlay();
    const again = await screen.findByRole("button", { name: "Vorschläge (2)" });
    expect(again).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(again);
    expect(screen.getByRole("button", { name: "Weitergehen" })).toBeInTheDocument();
  });

  describe("background turn", () => {
    beforeEach(() => {
      vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
      vi.spyOn(client, "submitTurn").mockResolvedValue({ input_id: INPUT_ID, status: "pending" });
    });

    it("shows the prompt at once as being narrated and locks and empties the input", async () => {
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...openInput("pending"), result: null });
      renderPlay();

      const field = await submitSpeech();

      expect(client.submitTurn).toHaveBeenCalledWith(RUN_ID, { player_input: "Ich spreche mit Bran." });
      expect(await screen.findByText("Du: Ich spreche mit Bran.")).toBeInTheDocument();
      expect(screen.getByText("wird erzählt…")).toBeInTheDocument();
      expect(field).toHaveValue("");
      expect(field).toBeDisabled();
      expect(screen.getByRole("button", { name: /Wird ausgeführt/ })).toBeDisabled();
    });

    it("submits on Enter but inserts a line break on Shift+Enter", async () => {
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...openInput("pending"), result: null });
      renderPlay();
      const input = await screen.findByPlaceholderText("Was tust du?");

      await userEvent.type(input, "Zeile eins{Shift>}{Enter}{/Shift}Zeile zwei");
      expect(client.submitTurn).not.toHaveBeenCalled();
      expect(input).toHaveValue("Zeile eins\nZeile zwei");

      await userEvent.type(input, "{Enter}");
      expect(client.submitTurn).toHaveBeenCalledWith(RUN_ID, { player_input: "Zeile eins\nZeile zwei" });
    });

    it("polls every 2 s, then reloads the run and offers the continuation options", async () => {
      vi.useFakeTimers({ shouldAdvanceTime: true });
      try {
        const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
        vi.spyOn(client, "fetchPlayerInput")
          .mockResolvedValueOnce({ ...openInput("pending"), result: null })
          .mockResolvedValue(doneInput(["Ich folge der Spur."]));
        renderPlay();
        await submitSpeech(user);
        expect(await screen.findByText("wird erzählt…")).toBeInTheDocument();
        vi.mocked(client.loadRun).mockResolvedValue(buildDocumentWithTurn(["Ich folge der Spur."]));

        await vi.advanceTimersByTimeAsync(2100);

        expect(await screen.findByText("Bran nickt langsam.")).toBeInTheDocument();
        expect(screen.queryByText("wird erzählt…")).not.toBeInTheDocument();
        expect(screen.getByRole("button", { name: "Ich folge der Spur." })).toBeInTheDocument();
        expect(screen.getByPlaceholderText("Was tust du?")).toBeEnabled();
      } finally {
        vi.useRealTimers();
      }
    });

    it("renders no chips and keeps the text field usable when a turn has no continuation options", async () => {
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue(doneInput([]));
      vi.mocked(client.loadRun).mockResolvedValueOnce(buildDocument()).mockResolvedValue(buildDocumentWithTurn());
      renderPlay();
      const field = await submitSpeech();

      expect(await screen.findByText("Bran nickt langsam.")).toBeInTheDocument();
      expect(document.querySelector(".play-continuation-chips")).toBeNull();
      expect(field).toBeEnabled();
    });

    it("submits an option on the second click and replaces the active one on another", async () => {
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue(doneInput(["Option A", "Option B"]));
      vi.mocked(client.loadRun)
        .mockResolvedValueOnce(buildDocument())
        .mockResolvedValue(buildDocumentWithTurn(["Option A", "Option B"]));
      renderPlay();
      const field = await submitSpeech();

      const optionA = await screen.findByRole("button", { name: "Option A" });
      const optionB = screen.getByRole("button", { name: "Option B" });
      await userEvent.click(optionA);
      expect(field).toHaveValue("Option A");
      expect(optionA).toHaveAttribute("aria-pressed", "true");
      await userEvent.click(optionB);
      expect(field).toHaveValue("Option B");
      expect(optionA).toHaveAttribute("aria-pressed", "false");

      await userEvent.type(field, "!");
      expect(optionB).toHaveAttribute("aria-pressed", "false");
      expect(client.submitTurn).toHaveBeenCalledTimes(1);

      await userEvent.click(optionB);
      await userEvent.click(optionB);
      expect(client.submitTurn).toHaveBeenLastCalledWith(RUN_ID, { player_input: "Option B" });
    });

    it("keeps a failed prompt with the error message and unlocks the input, without a reload button", async () => {
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({
        ...openInput("failed", { kind: "model_failure", message: "Das Modell antwortete nicht.", timeout_seconds: null }),
        result: null,
      });
      renderPlay();

      const field = await submitSpeech();

      expect(await screen.findByText("Fehler: Das Modell antwortete nicht.")).toBeInTheDocument();
      expect(screen.getByText("Du: Ich spreche mit Bran.")).toBeInTheDocument();
      expect(screen.queryByText("wird erzählt…")).not.toBeInTheDocument();
      expect(field).toBeEnabled();
      expect(screen.queryByRole("button", { name: "Neu laden" })).not.toBeInTheDocument();
    });

    it("offers the replay button on a prompt that failed while polling, without a reload", async () => {
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({
        ...openInput("failed", { kind: "model_failure", message: "Das Modell antwortete nicht.", timeout_seconds: null }),
        result: null,
      });
      const solo = buildDocument();
      solo.game_run.members = [solo.game_run.members[0]];
      vi.mocked(client.loadRun).mockResolvedValue(solo);
      renderPlay();
      await submitSpeech();

      await screen.findByText("Fehler: Das Modell antwortete nicht.");
      const buttons = screen.getAllByRole("button", { name: "Ab hier neu erzählen" });
      await userEvent.click(buttons[buttons.length - 1]);
      expect(screen.getByPlaceholderText("Was tust du?")).toHaveValue("Ich spreche mit Bran.");
    });

    it("names the time limit when the model timed out", async () => {
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({
        ...openInput("failed", { kind: "model_timeout", message: "Zeitüberschreitung.", timeout_seconds: 600 }),
        result: null,
      });
      renderPlay();

      await submitSpeech();

      expect(await screen.findByText("Zeitlimit von 600 s erreicht")).toBeInTheDocument();
    });

    it.each([
      ["run_not_active", "Diese Geschichte läuft nicht mehr. Lade sie neu, um den aktuellen Stand zu sehen."],
      ["turn_in_progress", "Es läuft bereits ein Zug. Warte, bis er fertig ist."],
    ])("shows the %s message and keeps the typed text when the submission is refused", async (code, message) => {
      vi.mocked(client.submitTurn).mockRejectedValue(new ApiError(409, { error: code, detail: "x" }));
      renderPlay();

      const field = await submitSpeech();

      expect(await screen.findByText(message)).toBeInTheDocument();
      expect(field).toHaveValue("Ich spreche mit Bran.");
      expect(screen.queryByText("wird erzählt…")).not.toBeInTheDocument();
    });

    it("shows the prompt as a player bubble in the chat view", async () => {
      localStorage.setItem("play.viewMode", "chat");
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...openInput("pending"), result: null });
      renderPlay();

      await submitSpeech();

      const bubble = (await screen.findByText("Ich spreche mit Bran.")).closest(".chat-bubble");
      expect(bubble).toHaveClass("chat-bubble--player");
      expect(screen.getByText("wird erzählt…")).toBeInTheDocument();
    });
  });

  describe("automatic scene image", () => {
    function sceneImage(turn: number, status: SceneImage["status"] = "ready"): SceneImage {
      return {
        image_id: `image-${turn}`,
        run_id: RUN_ID,
        turn_sequence: turn,
        status,
        model: null,
        prompt_style: "sentences",
        loras: [],
        refine: false,
        refine_model: null,
        refine_strength: 0.35,
        width: 1,
        height: 1,
        seed: 1,
        prompt: null,
        compact_prompt: null,
        error_message: null,
        created_at: TIMESTAMP,
        completed_at: null,
      };
    }

    /** The answer for the finished turn 2. */
    function doneTurnTwo() {
      const done = doneInput();
      done.result.state = buildDocumentWithTurn().game_state;
      return done;
    }

    beforeEach(() => {
      vi.mocked(client.fetchSceneImageCapabilities).mockResolvedValue({ enabled: true, turn_window: 3 });
      vi.spyOn(client, "fetchSceneImageAutomation").mockResolvedValue({ enabled: true, every_turns: 2 });
      vi.spyOn(client, "listSceneImages").mockResolvedValue({ images: [] });
      vi.spyOn(client, "createSceneImage").mockResolvedValue(sceneImage(2, "pending"));
      vi.spyOn(client, "submitTurn").mockResolvedValue({ input_id: INPUT_ID, status: "pending" });
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue(doneTurnTwo());
      vi.spyOn(client, "loadRun")
        .mockResolvedValueOnce(buildDocument())
        .mockResolvedValue(buildDocumentWithTurn());
    });

    it("creates an image for the finished turn once it is due", async () => {
      renderPlay();
      await submitSpeech();

      await waitFor(() => expect(client.createSceneImage).toHaveBeenCalledWith(RUN_ID, 2));
      expect(client.createSceneImage).toHaveBeenCalledTimes(1);
    });

    it("creates none while the latest image is too recent", async () => {
      vi.mocked(client.listSceneImages).mockResolvedValue({ images: [sceneImage(1)] });
      renderPlay();
      await submitSpeech();

      await screen.findByText("Bran nickt langsam.");
      await waitFor(() => expect(client.fetchSceneImageAutomation).toHaveBeenCalled());
      await waitFor(() => expect(vi.mocked(client.listSceneImages).mock.calls.length).toBeGreaterThan(1));
      expect(client.createSceneImage).not.toHaveBeenCalled();
    });

    it("creates none while the automation is switched off", async () => {
      vi.mocked(client.fetchSceneImageAutomation).mockResolvedValue({ enabled: false, every_turns: 1 });
      renderPlay();
      await submitSpeech();

      await screen.findByText("Bran nickt langsam.");
      await waitFor(() => expect(client.fetchSceneImageAutomation).toHaveBeenCalled());
      expect(client.createSceneImage).not.toHaveBeenCalled();
    });

    it("does not even ask for the rule where scene images are off", async () => {
      vi.mocked(client.fetchSceneImageCapabilities).mockResolvedValue(CAPABILITIES_DISABLED);
      renderPlay();
      await submitSpeech();

      await screen.findByText("Bran nickt langsam.");
      expect(client.fetchSceneImageAutomation).not.toHaveBeenCalled();
      expect(client.createSceneImage).not.toHaveBeenCalled();
    });

    it("creates none just because a story is opened", async () => {
      vi.mocked(client.loadRun).mockReset().mockResolvedValue(buildDocumentWithTurn());
      renderPlay();

      await screen.findByText("Bran nickt langsam.");
      expect(client.fetchSceneImageAutomation).not.toHaveBeenCalled();
      expect(client.createSceneImage).not.toHaveBeenCalled();
    });

    it("reads the rule anew for every turn, so an admin's change applies to running games", async () => {
      vi.mocked(client.fetchSceneImageAutomation).mockResolvedValueOnce({ enabled: false, every_turns: 2 });
      renderPlay();
      await submitSpeech();
      await waitFor(() => expect(client.fetchSceneImageAutomation).toHaveBeenCalledTimes(1));
      await screen.findByText("Bran nickt langsam.");

      const third = doneTurnTwo();
      third.input_id = "in-3";
      third.result.state.story.current_turn_sequence = 3;
      vi.mocked(client.submitTurn).mockResolvedValue({ input_id: "in-3", status: "pending" });
      vi.mocked(client.fetchPlayerInput).mockResolvedValue(third);
      await submitSpeech();

      await waitFor(() => expect(client.createSceneImage).toHaveBeenCalledWith(RUN_ID, 3));
    });

    it("drops the message of a failed start with the next finished turn", async () => {
      vi.mocked(client.createSceneImage).mockRejectedValueOnce(
        new ApiError(500, { error: "scene_image_configuration_invalid", detail: "Passt nicht zum Katalog." }),
      );
      renderPlay();
      await submitSpeech();
      await screen.findByText(/Passt nicht zum Katalog\./);

      const third = doneTurnTwo();
      third.input_id = "in-3";
      vi.mocked(client.fetchSceneImageAutomation).mockResolvedValue({ enabled: false, every_turns: 2 });
      vi.mocked(client.submitTurn).mockResolvedValue({ input_id: "in-3", status: "pending" });
      vi.mocked(client.fetchPlayerInput).mockResolvedValue(third);
      await submitSpeech();

      await waitFor(() => expect(screen.queryByText(/Passt nicht zum Katalog\./)).not.toBeInTheDocument());
    });

    it("keeps the finished turn and says so when the image cannot be started", async () => {
      vi.mocked(client.createSceneImage).mockRejectedValue(
        new ApiError(500, { error: "scene_image_configuration_invalid", detail: "Passt nicht zum Katalog." }),
      );
      renderPlay();
      await submitSpeech();

      expect(await screen.findByText(/Passt nicht zum Katalog\./)).toBeInTheDocument();
      expect(screen.getByText("Bran nickt langsam.")).toBeInTheDocument();
      expect(screen.getByPlaceholderText("Was tust du?")).toBeEnabled();
    });
  });

  describe("after a reload", () => {
    it("shows a pending open input, locks the input and resumes polling", async () => {
      vi.spyOn(client, "loadRun").mockResolvedValue({ ...buildDocument(), open_input: openInput("pending") });
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...openInput("pending"), result: null });
      renderPlay();

      expect(await screen.findByText("Du: Ich spreche mit Bran.")).toBeInTheDocument();
      expect(screen.getByText("wird erzählt…")).toBeInTheDocument();
      expect(screen.getByPlaceholderText("Was tust du?")).toBeDisabled();
      await waitFor(() => expect(client.fetchPlayerInput).toHaveBeenCalledWith(RUN_ID, INPUT_ID));
    });

    it("shows a failed open input with its error and does not poll", async () => {
      vi.spyOn(client, "loadRun").mockResolvedValue({
        ...buildDocument(),
        open_input: openInput("failed", { kind: "model_timeout", message: "x", timeout_seconds: 90 }),
      });
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...openInput("pending"), result: null });
      renderPlay();

      expect(await screen.findByText("Zeitlimit von 90 s erreicht")).toBeInTheDocument();
      expect(screen.getByText("Du: Ich spreche mit Bran.")).toBeInTheDocument();
      expect(screen.getByPlaceholderText("Was tust du?")).toBeEnabled();
      expect(client.fetchPlayerInput).not.toHaveBeenCalled();
    });
  });

  describe("Ab hier neu erzählen", () => {
    const REPLAY = "Ab hier neu erzählen";
    const member = { issuer: "i", subject: "s", game_role: "owner" as const, controlled_entity_ids: [] };

    /** One member, turn-1 and turn-2 (input in-1) answered. */
    function soloDocument(): GameDocument {
      const doc = buildDocumentWithTurn();
      doc.game_run.members = [member];
      doc.game_state.story.turns[0].input_id = "in-0";
      return doc;
    }

    beforeEach(() => {
      vi.spyOn(client, "loadRun").mockResolvedValue(soloDocument());
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue({ ...openInput("pending"), result: null });
    });

    it("offers the button on every answered prompt of a single-member run", async () => {
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      expect(screen.getAllByRole("button", { name: REPLAY })).toHaveLength(2);
    });

    it("hides the button when the run has several members", async () => {
      const doc = soloDocument();
      doc.game_run.members = [member, { ...member, subject: "s2" }];
      vi.mocked(client.loadRun).mockResolvedValue(doc);
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      expect(screen.queryByRole("button", { name: REPLAY })).not.toBeInTheDocument();
    });

    it("hides the button while an input is running", async () => {
      const running = { ...openInput("pending", null, "Neu."), input_id: "in-5" };
      vi.mocked(client.loadRun).mockResolvedValue({ ...soloDocument(), open_input: running });
      vi.mocked(client.fetchPlayerInput).mockResolvedValue({ ...running, result: null });
      renderPlay();
      await screen.findByText("wird erzählt…");
      expect(screen.queryByRole("button", { name: REPLAY })).not.toBeInTheDocument();
    });

    it("shows the button in the chat view too", async () => {
      localStorage.setItem("play.viewMode", "chat");
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      expect(screen.getAllByRole("button", { name: REPLAY })).toHaveLength(2);
    });

    const FIELD = "Was tust du?";

    it("shows the replay button as an icon with a hover text", async () => {
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      expect(screen.getAllByRole("button", { name: REPLAY })[0]).toHaveAttribute("title", REPLAY);
    });

    it("writes the prompt into the prompt field with the number of later turns", async () => {
      renderPlay();
      await screen.findByText("Bran nickt langsam.");

      await userEvent.click(screen.getAllByRole("button", { name: REPLAY })[0]);

      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      expect(screen.getByPlaceholderText(FIELD)).toHaveValue("Ich untersuche die Laterne.");
      expect(screen.getByPlaceholderText(FIELD)).toHaveFocus();
      expect(screen.getByRole("note")).toHaveTextContent("1 späterer Zug wird archiviert");
    });

    it("names no later turns for the last prompt and clears the field on cancel", async () => {
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      await userEvent.click(screen.getAllByRole("button", { name: REPLAY })[1]);
      expect(screen.queryByText(/archiviert/)).not.toBeInTheDocument();

      await userEvent.click(screen.getByRole("button", { name: "Abbrechen" }));
      expect(screen.getByPlaceholderText(FIELD)).toHaveValue("");
      expect(screen.queryByRole("button", { name: "Abbrechen" })).not.toBeInTheDocument();
    });

    it("replays an unchanged prompt under the same input id and reloads the run", async () => {
      vi.spyOn(client, "replayInput").mockResolvedValue({ input_id: "in-0", status: "pending" });
      vi.spyOn(client, "submitTurn");
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      vi.mocked(client.loadRun).mockResolvedValue({ ...soloDocument(), game_state: { ...buildDocument().game_state }, open_input: { ...openInput("pending", null, "Ich untersuche die Laterne."), input_id: "in-0" } });

      await userEvent.click(screen.getAllByRole("button", { name: REPLAY })[0]);
      await userEvent.click(screen.getByRole("button", { name: "Neu erzählen" }));

      expect(client.replayInput).toHaveBeenCalledWith(RUN_ID, "in-0", { player_input: "Ich untersuche die Laterne." });
      expect(client.submitTurn).not.toHaveBeenCalled();
      await waitFor(() => expect(screen.queryByText("Bran nickt langsam.")).not.toBeInTheDocument());
      expect(await screen.findByText("wird erzählt…")).toBeInTheDocument();
      await waitFor(() => expect(client.fetchPlayerInput).toHaveBeenCalledWith(RUN_ID, "in-0"), { timeout: 3500 });
      expect(screen.getByPlaceholderText(FIELD)).toBeDisabled();
    });

    it("replays an edited prompt and follows the new input id", async () => {
      vi.spyOn(client, "replayInput").mockResolvedValue({ input_id: "in-9", status: "pending" });
      vi.mocked(client.fetchPlayerInput).mockResolvedValue({
        ...openInput("pending", null, "Ich lösche die Laterne."),
        input_id: "in-9",
        result: null,
      });
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      vi.mocked(client.loadRun).mockResolvedValue({ ...soloDocument(), game_state: { ...buildDocument().game_state } });

      await userEvent.click(screen.getAllByRole("button", { name: REPLAY })[0]);
      const field = screen.getByPlaceholderText(FIELD);
      await userEvent.clear(field);
      await userEvent.type(field, "Ich lösche die Laterne.");
      await userEvent.click(screen.getByRole("button", { name: "Neu erzählen" }));

      expect(client.replayInput).toHaveBeenCalledWith(RUN_ID, "in-0", { player_input: "Ich lösche die Laterne." });
      expect(await screen.findByText("Du: Ich lösche die Laterne.")).toBeInTheDocument();
      await waitFor(() => expect(client.fetchPlayerInput).toHaveBeenCalledWith(RUN_ID, "in-9"), { timeout: 3500 });
    });

    it("does not confirm an empty prompt", async () => {
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      await userEvent.click(screen.getAllByRole("button", { name: REPLAY })[0]);
      await userEvent.clear(screen.getByPlaceholderText(FIELD));
      expect(screen.getByRole("button", { name: "Neu erzählen" })).toBeDisabled();
    });

    it("offers the button on a failed open input, without an archive note", async () => {
      vi.mocked(client.loadRun).mockResolvedValue({
        ...soloDocument(),
        open_input: {
          ...openInput("failed", { kind: "model_timeout", message: "x", timeout_seconds: 90 }, "Ich renne."),
          input_id: "in-5",
        },
      });
      vi.spyOn(client, "replayInput").mockResolvedValue({ input_id: "in-5", status: "pending" });
      renderPlay();
      await screen.findByText("Zeitlimit von 90 s erreicht");

      const buttons = screen.getAllByRole("button", { name: REPLAY });
      expect(buttons).toHaveLength(3);
      await userEvent.click(buttons[2]);
      expect(screen.getByPlaceholderText(FIELD)).toHaveValue("Ich renne.");
      expect(screen.queryByText(/archiviert/)).not.toBeInTheDocument();
    });

    it("explains a refusal next to the prompt field and reloads the run", async () => {
      vi.spyOn(client, "replayInput").mockRejectedValue(
        new ApiError(409, { error: "rewind_multiplayer", detail: "x" }),
      );
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      await userEvent.click(screen.getAllByRole("button", { name: REPLAY })[0]);
      await userEvent.click(screen.getByRole("button", { name: "Neu erzählen" }));

      expect(await screen.findByText(/mehr als ein Mitglied/)).toBeInTheDocument();
      expect(screen.getByPlaceholderText(FIELD)).toHaveValue("Ich untersuche die Laterne.");
      expect(client.loadRun).toHaveBeenCalledTimes(2);
    });
  });

  describe("Weitererzählen", () => {
    const FIELD = "Was tust du?";
    const REPLAY = "Ab hier neu erzählen";
    const REPLAY_ABOVE = "Abschnitt darüber neu erzählen";
    const member = { issuer: "i", subject: "s", game_role: "owner" as const, controlled_entity_ids: [] };
    const pendingWithoutText = () => ({ ...openInput("pending"), text: null, result: null });

    /** One member; turn 2 was continued without a player input. */
    function continuedDocument(): GameDocument {
      const doc = buildDocumentWithTurn();
      doc.game_run.members = [member];
      doc.game_state.story.turns[0].input_id = "in-0";
      doc.game_state.story.turns[1].player_input = null;
      return doc;
    }

    const continueButton = () => screen.getByRole("button", { name: "Weitererzählen" });
    /** The one button beside the field; its name says what a click does. */
    const actionButton = () => {
      const buttons = document.querySelectorAll<HTMLButtonElement>(".play-action-row button");
      expect(buttons).toHaveLength(1);
      return buttons[0];
    };

    beforeEach(() => {
      vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
      vi.spyOn(client, "submitTurn").mockResolvedValue({ input_id: INPUT_ID, status: "pending" });
      vi.spyOn(client, "fetchPlayerInput").mockResolvedValue(pendingWithoutText());
    });

    it("shares one button with the action, named after what the field holds", async () => {
      renderPlay();
      const field = await screen.findByPlaceholderText(FIELD);
      const button = actionButton();
      expect(button).toHaveAccessibleName("Weitererzählen");
      expect(button).toBeEnabled();

      await userEvent.type(field, "Ich warte.");
      expect(actionButton()).toBe(button);
      expect(button).toHaveAccessibleName("Handlung ausführen");
      expect(button).toBeEnabled();

      await userEvent.clear(field);
      await userEvent.type(field, "   ");
      expect(button).toHaveAccessibleName("Weitererzählen");
    });

    it("needs a click: Enter in the empty field sends nothing", async () => {
      renderPlay();
      const field = await screen.findByPlaceholderText(FIELD);

      await userEvent.type(field, "{Enter}");
      expect(client.submitTurn).not.toHaveBeenCalled();

      await userEvent.type(field, "Ich warte.{Enter}");
      expect(client.submitTurn).toHaveBeenCalledWith(RUN_ID, { player_input: "Ich warte." });
    });

    it("sends a turn without input and shows no player line while it runs", async () => {
      renderPlay();
      await screen.findByPlaceholderText(FIELD);

      await userEvent.click(continueButton());

      expect(client.submitTurn).toHaveBeenCalledWith(RUN_ID, { player_input: null });
      expect(await screen.findByText("wird erzählt…")).toBeInTheDocument();
      expect(screen.getAllByText(/^Du:/)).toHaveLength(1);
      expect(actionButton()).toHaveAccessibleName("Wird ausgeführt …");
      expect(actionButton()).toBeDisabled();
      expect(screen.getByPlaceholderText(FIELD)).toBeDisabled();
    });

    it("shows no player bubble for a running turn without input in the chat", async () => {
      localStorage.setItem("play.viewMode", "chat");
      renderPlay();
      await screen.findByPlaceholderText(FIELD);

      await userEvent.click(continueButton());

      await screen.findByText("wird erzählt…");
      expect(document.querySelector("[data-open-prompt] .chat-bubble--player")).toBeNull();
    });

    it("shows no player line in the history, in text and chat view", async () => {
      vi.mocked(client.loadRun).mockResolvedValue(continuedDocument());
      renderPlay();
      await screen.findByText("Bran nickt langsam.");
      expect(screen.getAllByText(/^Du:/)).toHaveLength(1);

      await userEvent.click(screen.getByRole("button", { name: "Chat-Ansicht" }));

      expect(document.querySelectorAll(".chat-bubble--player")).toHaveLength(1);
    });

    it.each([
      ["text", ".play-turn"],
      ["chat", ".chat-bubble--narrator"],
    ])("shows the continued text in the same box, below a line (%s view)", async (mode, box) => {
      localStorage.setItem("play.viewMode", mode);
      vi.mocked(client.loadRun).mockResolvedValue(continuedDocument());
      renderPlay();

      const continued = (await screen.findByText("Bran nickt langsam.")).closest(box)!;

      expect(continued).toBe(screen.getByText("Unter der Laterne glitzert ein silberner Faden.").closest(box));
      expect(within(continued as HTMLElement).getAllByRole("separator")).toHaveLength(1);
      // One set of buttons for the box, and a small one on the line for the text above it.
      expect(screen.getAllByRole("button", { name: REPLAY })).toHaveLength(1);
      expect(screen.getAllByRole("button", { name: REPLAY_ABOVE })).toHaveLength(1);
      // The scene shown for the scroll position follows the sections in their order.
      const marked = [...document.querySelectorAll<HTMLElement>("[data-turn]")];
      expect(marked.map((element) => element.dataset.turn)).toEqual(["0", "1", "2"]);
      expect(marked[1]).toHaveTextContent("Ich untersuche die Laterne.");
    });

    it("retells the text above the line with its stored input", async () => {
      vi.mocked(client.loadRun).mockResolvedValue(continuedDocument());
      vi.spyOn(client, "replayInput").mockResolvedValue({ input_id: "in-0", status: "pending" });
      renderPlay();

      await userEvent.click(await screen.findByRole("button", { name: REPLAY_ABOVE }));

      expect(screen.getByPlaceholderText(FIELD)).toHaveValue("Ich untersuche die Laterne.");
      expect(screen.getByRole("note")).toHaveTextContent("1 späterer Zug wird archiviert");
      await userEvent.click(screen.getByRole("button", { name: "Neu erzählen" }));
      expect(client.replayInput).toHaveBeenCalledWith(RUN_ID, "in-0", {
        player_input: "Ich untersuche die Laterne.",
      });
    });

    it("continues the opening in its box; the opening itself cannot be retold", async () => {
      const doc = continuedDocument();
      doc.game_state.story.turns = [{ ...doc.game_state.story.turns[1], sequence: 1 }];
      vi.mocked(client.loadRun).mockResolvedValue(doc);
      renderPlay();

      const box = (await screen.findByText("Bran nickt langsam.")).closest(".play-turn");

      expect(box).toBe(screen.getByText("Der Regen hatte die Spuren fast fortgespült.").closest(".play-turn"));
      expect(screen.queryByRole("button", { name: REPLAY_ABOVE })).not.toBeInTheDocument();
      expect(screen.getAllByRole("button", { name: REPLAY })).toHaveLength(1);
    });

    it.each([
      ["text", ".play-turn"],
      ["chat", ".chat-bubble--narrator"],
    ])("narrates in the box of the last text (%s view)", async (mode, box) => {
      localStorage.setItem("play.viewMode", mode);
      renderPlay();
      await screen.findByPlaceholderText(FIELD);

      await userEvent.click(continueButton());

      const status = await screen.findByText("wird erzählt…");
      expect(status.closest(box)).toBe(
        screen.getByText("Unter der Laterne glitzert ein silberner Faden.").closest(box),
      );
    });

    it("retells a turn without input with the empty field, by click only", async () => {
      vi.mocked(client.loadRun).mockResolvedValue(continuedDocument());
      vi.spyOn(client, "replayInput").mockResolvedValue({ input_id: INPUT_ID, status: "pending" });
      renderPlay();
      await screen.findByText("Bran nickt langsam.");

      await userEvent.click(screen.getByRole("button", { name: REPLAY }));

      expect(screen.getByPlaceholderText(FIELD)).toHaveValue("");
      expect(actionButton()).toHaveAccessibleName("Neu erzählen");
      await userEvent.type(screen.getByPlaceholderText(FIELD), "{Enter}");
      expect(client.replayInput).not.toHaveBeenCalled();
      await userEvent.click(screen.getByRole("button", { name: "Neu erzählen" }));
      expect(client.replayInput).toHaveBeenCalledWith(RUN_ID, INPUT_ID, { player_input: null });
      expect(client.submitTurn).not.toHaveBeenCalled();
    });

    it("retells a turn without input with an own input", async () => {
      vi.mocked(client.loadRun).mockResolvedValue(continuedDocument());
      vi.spyOn(client, "replayInput").mockResolvedValue({ input_id: "in-9", status: "pending" });
      renderPlay();
      await screen.findByText("Bran nickt langsam.");

      await userEvent.click(screen.getByRole("button", { name: REPLAY }));
      await userEvent.type(screen.getByPlaceholderText(FIELD), "Ich winke.");
      await userEvent.click(screen.getByRole("button", { name: "Neu erzählen" }));

      expect(client.replayInput).toHaveBeenCalledWith(RUN_ID, INPUT_ID, { player_input: "Ich winke." });
    });

    it("shows a failed turn without input and lets it be repeated", async () => {
      vi.mocked(client.loadRun).mockResolvedValue({
        ...continuedDocument(),
        open_input: {
          ...openInput("failed", { kind: "model_timeout", message: "x", timeout_seconds: 90 }),
          text: null,
          input_id: "in-5",
        },
      });
      vi.spyOn(client, "replayInput").mockResolvedValue({ input_id: "in-5", status: "pending" });
      renderPlay();
      const failure = await screen.findByText("Zeitlimit von 90 s erreicht");
      expect(failure.closest(".play-turn")).toBe(screen.getByText("Bran nickt langsam.").closest(".play-turn"));
      expect(screen.getAllByText(/^Du:/)).toHaveLength(1);
      expect(continueButton()).toBeEnabled();
      // The box's button repeats the failed turn; the finished texts keep theirs on the lines.
      expect(screen.getAllByRole("button", { name: REPLAY_ABOVE })).toHaveLength(2);

      await userEvent.click(screen.getByRole("button", { name: REPLAY }));
      await userEvent.click(screen.getByRole("button", { name: "Neu erzählen" }));

      expect(client.replayInput).toHaveBeenCalledWith(RUN_ID, "in-5", { player_input: null });
    });

    it("shows the message of a refused turn and can be pressed again", async () => {
      vi.mocked(client.submitTurn).mockRejectedValue(
        new ApiError(409, { error: "turn_in_progress", detail: "x" }),
      );
      renderPlay();
      await screen.findByPlaceholderText(FIELD);

      await userEvent.click(continueButton());

      expect(await screen.findByText(/Es läuft bereits ein Zug/)).toBeInTheDocument();
      expect(screen.getByPlaceholderText(FIELD)).toHaveValue("");
      expect(continueButton()).toBeEnabled();
    });
  });

  describe("view mode", () => {
    it("starts as flowing text and switches to a chat with the player on the right", async () => {
      vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
      renderPlay();
      await screen.findByText("Der Regen hatte die Spuren fast fortgespült.");
      expect(screen.getByText("Du: Ich untersuche die Laterne.")).toBeInTheDocument();

      await userEvent.click(screen.getByRole("button", { name: "Chat-Ansicht" }));

      expect(screen.queryByText("Du: Ich untersuche die Laterne.")).not.toBeInTheDocument();
      const playerBubble = screen.getByText("Ich untersuche die Laterne.").closest(".chat-bubble");
      expect(playerBubble).toHaveClass("chat-bubble--player");
      const narratorBubble = screen
        .getByText("Unter der Laterne glitzert ein silberner Faden.")
        .closest(".chat-bubble");
      expect(narratorBubble).toHaveClass("chat-bubble--narrator");
      expect(screen.getByRole("button", { name: "Fließtext" })).toBeInTheDocument();
    });

    it("remembers the chosen mode", async () => {
      vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
      renderPlay();
      await userEvent.click(await screen.findByRole("button", { name: "Chat-Ansicht" }));
      expect(localStorage.getItem("play.viewMode")).toBe("chat");
    });

    it("opens in chat mode when it was stored", async () => {
      localStorage.setItem("play.viewMode", "chat");
      vi.spyOn(client, "loadRun").mockResolvedValue(buildDocument());
      renderPlay();

      expect(await screen.findByRole("button", { name: "Fließtext" })).toBeInTheDocument();
    });
  });
});
