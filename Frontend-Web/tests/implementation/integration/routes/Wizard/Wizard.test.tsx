import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import { ApiError } from "../../../../../src/api/client";
import type { GameDocument, PromptProfileCatalog, RunProposal, GameConfiguration } from "../../../../../src/api/types";
import { EMPTY_PROFILE } from "../../../../../src/components/CharacterProfile/characterProfile";
import wizardReducer from "../../../../../src/features/wizard/wizardSlice";
import { Wizard } from "../../../../../src/routes/Wizard/Wizard";

function buildStore() {
  return configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer, wizard: wizardReducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
}

function renderWizard() {
  const router = createMemoryRouter(
    [
      { path: "/new", element: <Wizard /> },
      { path: "/stories/:runId", element: <div>Play-Route</div> },
    ],
    { initialEntries: ["/new"] },
  );
  const store = buildStore();
  render(
    <Provider store={store}>
      <RouterProvider router={router} />
    </Provider>,
  );
  return store;
}

function option(id: string, description = id) {
  return { id, description };
}

const catalog: PromptProfileCatalog = {
  package_id: "story.base",
  package_version: "1",
  categories: [
    { id: "genre", default_option_id: "dark_fantasy", options: [option("dark_fantasy"), option("science_fiction")] },
    { id: "tone", default_option_id: "balanced", options: [option("balanced"), option("dark")] },
    {
      id: "prose_style",
      default_option_id: "balanced",
      options: [option("balanced"), option("concise"), option("descriptive"), option("dialogue_driven")],
    },
    { id: "perspective", default_option_id: "third_person_limited", options: [option("third_person_limited")] },
    { id: "pacing", default_option_id: "balanced", options: [option("balanced"), option("slow"), option("fast")] },
    { id: "length", default_option_id: "standard", options: [option("short"), option("standard"), option("long")] },
    { id: "player_agency", default_option_id: "strict", options: [option("strict")] },
    {
      id: "consequence",
      default_option_id: "balanced",
      options: [option("balanced"), option("forgiving"), option("harsh")],
    },
    {
      id: "challenge",
      default_option_id: "balanced",
      options: [option("balanced"), option("narrative"), option("demanding")],
    },
    { id: "content_profile", default_option_id: "teen", options: [option("teen")] },
  ],
};

const proposal: RunProposal = {
  proposal_id: "33333333-3333-3333-3333-333333333333",
  continuation: {
    narration: "Der Regen hatte die Spuren fast fortgespült.\n\nElian betrat das Gasthaus und sah sich um.",
    options: [],
  },
  suggested_title: "Die Schatten von Auenfall",
  main_quest: null,
  suggested_player_entity_ids: ["char-1"],
  world: {
    entities: [
      { id: "char-1", kind: "character", label: "Elian", description: "", actor: null, conditions: [], aliases: [] },
      { id: "item-1", kind: "item", label: "Laterne", description: "", actor: null, conditions: [], aliases: [] },
    ],
    links: [],
    facts: [],
    knowledge: [],
    rules: [],
    goals: [],
    scene_location_ids: [],
  },
};

/** Same shape as `proposal`, but nobody is suggested as the player — used
 *  to test the "choose a player character" gate on the review step. */
const proposalWithoutSuggestedPlayer: RunProposal = {
  ...proposal,
  suggested_player_entity_ids: [],
};

const activeDocument: GameDocument = {
  schema_version: 1,
  continuation_options: [],
  game_run: {
    id: "44444444-4444-4444-4444-444444444444",
    name: "Die Schatten von Auenfall",
    status: "active",
    current_revision: 1,
    members: [],
    created_at: "2026-09-10T00:00:00Z",
    updated_at: "2026-09-10T00:00:00Z",
  },
  game_state: {
    run_id: "44444444-4444-4444-4444-444444444444",
    revision: 1,
    configuration: {} as GameConfiguration,
    world: { entities: [], links: [], facts: [], knowledge: [], rules: [], goals: [], scene_location_ids: [] },
    story: { turns: [], summaries: [], current_turn_sequence: 0, initialization: null },
  },
};

async function fillWeltStep(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("button", { name: "Weiter" }));
}

/** Defaults to naming a character — pass `null` to leave it blank. */
async function fillFigurStep(
  user: ReturnType<typeof userEvent.setup>,
  characterName: string | null = "Elian",
) {
  await user.type(await screen.findByLabelText("Prämisse"), "Ein Kurier verschwindet spurlos.");
  if (characterName) {
    await user.type(screen.getByLabelText("Name"), characterName);
  }
  await user.click(screen.getByRole("button", { name: "Weiter" }));
}

describe("Wizard", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows the generic tooling-error message when the catalog fails to load for a non-backend reason", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockRejectedValue(new Error("network down"));
    vi.spyOn(client, "reportFrontendError").mockResolvedValue(undefined);
    renderWizard();

    expect(
      await screen.findByText(
        "Ein technischer Fehler ist aufgetreten und wurde protokolliert. Bitte versuche es erneut.",
      ),
    ).toBeInTheDocument();
    expect(client.reportFrontendError).toHaveBeenCalled();
  });

  it("shows the backend's own message when the catalog fails to load with a typed API error", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockRejectedValue(
      new ApiError(500, { error: "prompt_package_configuration_invalid", detail: "Katalog defekt." }),
    );
    renderWizard();

    expect(await screen.findByText("Fehler: Katalog defekt.")).toBeInTheDocument();
  });

  it("Welt: preselects catalog defaults and lets the user change genre/tone, no title/premise fields", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    renderWizard();

    const darkFantasy = await screen.findByRole("button", { name: "Dark Fantasy" });
    expect(darkFantasy).toHaveAttribute("aria-pressed", "true");
    expect(screen.queryByLabelText("Titel")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Prämisse")).not.toBeInTheDocument();
    // tone is optional and never auto-seeded: it starts on the explicit
    // "Kein zusätzlicher Ton" chip, not on the catalog default.
    expect(screen.getByRole("button", { name: "Kein zusätzlicher Ton" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );

    await userEvent.click(screen.getByRole("button", { name: "Science Fiction" }));

    expect(screen.getByRole("button", { name: "Science Fiction" })).toHaveAttribute("aria-pressed", "true");
    expect(darkFantasy).toHaveAttribute("aria-pressed", "false");
  });

  it("Welt: tone can be explicitly picked and then cleared back to unset", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });

    const unsetChip = screen.getByRole("button", { name: "Kein zusätzlicher Ton" });
    expect(unsetChip).toHaveAttribute("aria-pressed", "true");

    await userEvent.click(screen.getByRole("button", { name: "Dark" }));

    expect(screen.getByRole("button", { name: "Dark" })).toHaveAttribute("aria-pressed", "true");
    expect(unsetChip).toHaveAttribute("aria-pressed", "false");

    await userEvent.click(unsetChip);

    expect(unsetChip).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Dark" })).toHaveAttribute("aria-pressed", "false");
  });

  it("Welt: shows Inhaltsprofil and Erzählperspektive, and 'Weiter' is always enabled", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });

    expect(screen.getByText("Inhaltsprofil")).toBeInTheDocument();
    expect(screen.getByText("Erzählperspektive")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Weiter" })).toBeEnabled();
  });

  it("Figur: shows Prämisse and Handlungsfreiheit; in Regie mode 'Weiter' requires only the premise", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);

    expect(await screen.findByRole("heading", { name: "Figur & Prämisse" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Weiter" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Regie" }));
    await user.type(screen.getByLabelText("Prämisse"), "Ein Kurier verschwindet spurlos.");

    expect(screen.getByText("32 / 500")).toBeInTheDocument();
    expect(screen.getByText("Handlungsfreiheit")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Weiter" })).toBeEnabled();
  });

  it("Figur: Ich-Charakter (player mode) proceeds without a name, but not with only a description", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await user.type(await screen.findByLabelText("Prämisse"), "Ein Kurier verschwindet spurlos.");

    expect(screen.getByRole("button", { name: "Weiter" })).toBeEnabled();

    await user.type(screen.getByLabelText("Wer bist du?"), "Ein Reisender");

    expect(screen.getByRole("button", { name: "Weiter" })).toBeDisabled();
    expect(screen.getByText(/Gib deiner Figur einen Namen/)).toBeInTheDocument();

    await user.type(screen.getByLabelText("Name"), "Elian");

    expect(screen.getByRole("button", { name: "Weiter" })).toBeEnabled();
  });

  it("Figur: the optional profile opens on demand and is only offered for the own character", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    const proposeRun = vi.spyOn(client, "proposeRun").mockResolvedValue(proposal);
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await screen.findByLabelText("Prämisse");

    expect(screen.queryByLabelText("Alter")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Steckbrief (freiwillig)" }));
    await user.type(screen.getByLabelText("Alter"), "Mitte 30");
    await user.click(screen.getByRole("button", { name: "Regie" }));
    expect(screen.queryByRole("button", { name: "Steckbrief (freiwillig)" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Ich-Charakter" }));
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));

    await screen.findByRole("heading", { name: "Geschichte bestätigen" });
    expect(proposeRun.mock.calls[0][0].controllable_characters[0]).toMatchObject({
      name: "Elian",
      profile: { age: "Mitte 30" },
    });
  });

  it("Bestätigen: shows what is known about a character and sends the changes", async () => {
    const [elian, ...others] = proposal.world.entities;
    const profile = { ...EMPTY_PROFILE, age: "Mitte 30", gender: "female" as const, traits: "stur" };
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun").mockResolvedValue({
      ...proposal,
      world: { ...proposal.world, entities: [{ ...elian, description: "Ein Kurier.", profile }, ...others] },
    });
    const confirmRun = vi.spyOn(client, "confirmRun").mockResolvedValue(activeDocument);
    vi.spyOn(client, "startPlaythrough").mockResolvedValue(activeDocument);
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));

    expect(await screen.findByText("Ein Kurier. · Mitte 30 · weiblich · stur")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Angaben zu Elian" }));
    await user.clear(screen.getByLabelText("Alter"));
    await user.type(screen.getByLabelText("Alter"), "Ende 20");
    await user.click(screen.getByRole("button", { name: "Geschichte beginnen" }));

    await screen.findByText("Play-Route");
    expect(confirmRun.mock.calls[0][0].character_decisions).toEqual([
      { entity_id: "char-1", role: "player", removed: false, profile: { ...profile, age: "Ende 20" } },
    ]);
  });

  it("Figur: Regie (director mode) proceeds without a character name", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await user.click(screen.getByRole("button", { name: "Regie" }));
    await fillFigurStep(user, null);

    expect(await screen.findByRole("heading", { name: "Erzählstil" })).toBeInTheDocument();
  });

  it("Stil: shows preset cards, 'Ausgewogen' selected by default, custom section starts collapsed", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);

    expect(screen.getByRole("button", { name: /Ausgewogen/ })).toHaveClass("wizard-preset-card--selected");
    expect(screen.queryByText("Prosastil")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Eigene Kombination wählen" }));

    expect(screen.getByText("Prosastil")).toBeInTheDocument();
  });

  it("Stil: offers quests, on by default, without opening the own combination", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    const proposeRun = vi.spyOn(client, "proposeRun").mockResolvedValue(proposal);
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);

    const quests = screen.getByRole("checkbox", { name: "Quests" });
    expect(quests).toBeChecked();
    expect(quests).toHaveAccessibleDescription(
      "Deine Geschichte bekommt eine Hauptquest. Schalte sie aus, wenn du lieber ohne Ziel spielst. Du kannst das im Spiel jederzeit ändern.",
    );
    await user.click(quests);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));

    await screen.findByRole("heading", { name: "Geschichte bestätigen" });
    expect(proposeRun.mock.calls[0][0].quests_enabled).toBe(false);
  });

  it("Stil: picking a preset sets all five underlying fields", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);

    await user.click(screen.getByRole("button", { name: /Schnell & Intensiv/ }));
    await user.click(screen.getByRole("button", { name: "Eigene Kombination wählen" }));

    expect(screen.getByRole("button", { name: "Concise" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Fast" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Short" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Harsh" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Demanding" })).toHaveAttribute("aria-pressed", "true");
  });

  it("walks through Welt -> Figur -> Stil -> Vorschlag -> Geschichte beginnen and navigates to the new run", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun").mockResolvedValue(proposal);
    vi.spyOn(client, "confirmRun").mockResolvedValue({ ...activeDocument, game_run: { ...activeDocument.game_run, status: "draft" } });
    vi.spyOn(client, "startPlaythrough").mockResolvedValue(activeDocument);

    const user = userEvent.setup();
    const store = renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });

    await fillWeltStep(user);
    expect(await screen.findByRole("heading", { name: "Figur & Prämisse" })).toBeInTheDocument();

    await fillFigurStep(user, "Elian");
    expect(await screen.findByRole("heading", { name: "Erzählstil" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));

    expect(await screen.findByRole("heading", { name: "Geschichte bestätigen" })).toBeInTheDocument();
    // Regression: submitting without touching any Stil options must still
    // send the catalog's defaults, not empty strings (the backend rejects
    // those with a 422 string_too_short per field). tone is the one
    // exception: it stays unset unless the user explicitly picks one, so it
    // must be omitted from the payload rather than defaulted.
    expect(client.proposeRun).toHaveBeenCalledWith(
      expect.objectContaining({
        prompt_profile: {
          genre: "dark_fantasy",
          prose_style: "balanced",
          perspective: "third_person_limited",
          pacing: "balanced",
          length: "standard",
          player_agency: "strict",
          consequence: "balanced",
          challenge: "balanced",
          content_profile: "teen",
        },
      }),
    );
    // Opening narration renders as real paragraphs, not one text block.
    expect(screen.getByText("Der Regen hatte die Spuren fast fortgespült.")).toBeInTheDocument();
    expect(screen.getByText("Elian betrat das Gasthaus und sah sich um.")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Die Schatten von Auenfall")).toBeInTheDocument();
    expect(screen.getAllByText("Elian").length).toBeGreaterThan(0);
    expect(screen.getByText("Laterne")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Geschichte beginnen" }));

    expect(await screen.findByText("Play-Route")).toBeInTheDocument();
    // The next new story starts from an empty wizard.
    expect(store.getState().wizard).toEqual(wizardReducer(undefined, { type: "@@INIT" }));
  });

  it("walks through the wizard with a main quest and sends the changed title", async () => {
    const confirmRun = vi.spyOn(client, "confirmRun").mockResolvedValue(activeDocument);
    vi.spyOn(client, "startPlaythrough").mockResolvedValue(activeDocument);
    const user = await openReview(mainQuest);
    expect(client.proposeRun).toHaveBeenCalledWith(expect.objectContaining({ quests_enabled: true }));

    await user.clear(screen.getByLabelText("Titel"));
    await user.type(screen.getByLabelText("Titel"), "Lio finden");
    await user.click(screen.getByRole("button", { name: "Geschichte beginnen" }));

    expect(await screen.findByText("Play-Route")).toBeInTheDocument();
    expect(confirmRun).toHaveBeenCalledWith({
      proposal_id: proposal.proposal_id,
      run_name: "Die Schatten von Auenfall",
      character_decisions: [{ entity_id: "char-1", role: "player", removed: false }],
      item_decisions: [{ entity_id: "item-1", removed: false }],
      main_quest: { title: "Lio finden" },
    });
  });

  it("walks through the wizard without quests and sends none", async () => {
    const confirmRun = vi.spyOn(client, "confirmRun").mockResolvedValue(activeDocument);
    vi.spyOn(client, "startPlaythrough").mockResolvedValue(activeDocument);
    const user = await openReview(null, false);
    expect(client.proposeRun).toHaveBeenCalledWith(expect.objectContaining({ quests_enabled: false }));

    await user.click(screen.getByRole("button", { name: "Geschichte beginnen" }));

    expect(await screen.findByText("Play-Route")).toBeInTheDocument();
    expect(confirmRun.mock.calls[0][0]).not.toHaveProperty("main_quest");
  });

  it("Bestätigen: disables 'Geschichte beginnen' until a character is marked as player", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun").mockResolvedValue(proposalWithoutSuggestedPlayer);

    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));
    await screen.findByRole("heading", { name: "Geschichte bestätigen" });

    expect(screen.getByText("Wähle eine Figur als Spieler, bevor du beginnst.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Geschichte beginnen" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Spieler" }));

    expect(screen.queryByText("Wähle eine Figur als Spieler, bevor du beginnst.")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Geschichte beginnen" })).toBeEnabled();
  });

  const mainQuest = {
    title: "Den Bruder finden",
    description: "Lio ist verschwunden.",
    stages: [{ text: "Den Bruder finden", target: 1 }],
  };
  const noQuestHint = "Für diese Geschichte gibt es noch keine Hauptquest. Im Spiel kannst du unter „Ziele“ eine starten.";

  async function openReview(mainQuestOfProposal: RunProposal["main_quest"], quests = true) {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun").mockResolvedValue({ ...proposal, main_quest: mainQuestOfProposal });
    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    if (!quests) {
      await user.click(screen.getByRole("checkbox", { name: "Quests" }));
    }
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));
    await screen.findByRole("heading", { name: "Geschichte bestätigen" });
    return user;
  }

  it("Bestätigen: shows the main quest after the story name, both texts open", async () => {
    await openReview(mainQuest);

    const title = screen.getByLabelText("Titel");
    expect(title).toHaveValue("Den Bruder finden");
    expect(title).toHaveAttribute("maxlength", "120");
    expect(screen.getByLabelText("Worum es geht")).toHaveValue("Lio ist verschwunden.");
    expect(screen.getByLabelText("Worum es geht")).toHaveAttribute("maxlength", "1000");
    expect(screen.getByRole("group", { name: "Hauptquest" })).toBeInTheDocument();
    expect(screen.getByLabelText("Name der Geschichte").compareDocumentPosition(title)).toBe(
      Node.DOCUMENT_POSITION_FOLLOWING,
    );
  });

  it("Bestätigen: cannot start with an empty quest text and says why", async () => {
    const user = await openReview(mainQuest);
    const hint = "Gib der Hauptquest einen Titel, beschreibe, worum es geht, und gib jeder Etappe einen Text.";
    expect(screen.queryByText(hint)).not.toBeInTheDocument();

    await user.clear(screen.getByLabelText("Titel"));

    expect(screen.getByText(hint)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Geschichte beginnen" })).toBeDisabled();
  });

  it("Bestätigen: keeps a text longer than the field allows and confirms it unchanged", async () => {
    const long = "Titel ".repeat(30).trim();
    const confirmRun = vi.spyOn(client, "confirmRun").mockResolvedValue(activeDocument);
    vi.spyOn(client, "startPlaythrough").mockResolvedValue(activeDocument);
    const user = await openReview({ ...mainQuest, title: long });

    expect(screen.getByLabelText("Titel")).toHaveValue(long);
    await user.click(screen.getByRole("button", { name: "Geschichte beginnen" }));

    await screen.findByText("Play-Route");
    expect(confirmRun.mock.calls[0][0]).not.toHaveProperty("main_quest");
  });

  it("Bestätigen: shows the stages and sends the changed list", async () => {
    const confirmRun = vi.spyOn(client, "confirmRun").mockResolvedValue(activeDocument);
    vi.spyOn(client, "startPlaythrough").mockResolvedValue(activeDocument);
    const user = await openReview(mainQuest);

    expect(screen.getByLabelText("Etappe 1")).toHaveValue("Den Bruder finden");
    await user.selectOptions(screen.getByLabelText("Anzahl für Etappe 1"), "3");
    await user.click(screen.getByRole("button", { name: "Geschichte beginnen" }));

    await screen.findByText("Play-Route");
    expect(confirmRun.mock.calls[0][0].main_quest).toEqual({
      stages: [{ text: "Den Bruder finden", target: 3 }],
    });
  });

  it("Bestätigen: says so when quests are on but none came", async () => {
    await openReview(null);

    expect(screen.getByText(noQuestHint)).toBeInTheDocument();
    expect(screen.queryByLabelText("Titel")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Geschichte beginnen" })).toBeEnabled();
  });

  it("Bestätigen: says nothing about quests when they are off", async () => {
    await openReview(null, false);

    expect(screen.queryByText("Hauptquest")).not.toBeInTheDocument();
    expect(screen.queryByText(noQuestHint)).not.toBeInTheDocument();
  });

  it("Bestätigen: 'Zurück' returns to Stil so the options can be adjusted", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun").mockResolvedValue(proposal);

    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));
    await screen.findByRole("heading", { name: "Geschichte bestätigen" });

    await user.click(screen.getByRole("button", { name: "Zurück" }));

    expect(await screen.findByRole("heading", { name: "Erzählstil" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Vorschlag erstellen" })).toBeInTheDocument();
  });

  it("Bestätigen: 'Neu generieren' replaces the proposal with a new one and resets the decisions", async () => {
    const secondProposal: RunProposal = {
      ...proposal,
      proposal_id: "44444444-4444-4444-4444-444444444444",
      continuation: { narration: "Ein ganz anderer Anfang.", options: [] },
      suggested_title: "Der zweite Versuch",
    };
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    const proposeRun = vi
      .spyOn(client, "proposeRun")
      .mockResolvedValueOnce(proposal)
      .mockResolvedValueOnce(secondProposal);

    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));
    await screen.findByRole("heading", { name: "Geschichte bestätigen" });

    await user.click(screen.getByRole("button", { name: "Neu generieren" }));

    expect(await screen.findByText("Ein ganz anderer Anfang.")).toBeInTheDocument();
    expect(screen.queryByText("Der Regen hatte die Spuren fast fortgespült.")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Geschichte bestätigen" })).toBeInTheDocument();
    expect(screen.getByDisplayValue("Der zweite Versuch")).toBeInTheDocument();
    expect(proposeRun).toHaveBeenCalledTimes(2);
    expect(proposeRun.mock.calls[1][0]).toEqual(proposeRun.mock.calls[0][0]);
  });

  it("Bestätigen: 'Neu generieren' blocks starting while the new proposal is loading", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    let resolveSecond: (value: RunProposal) => void = () => {};
    vi.spyOn(client, "proposeRun")
      .mockResolvedValueOnce(proposal)
      .mockReturnValueOnce(new Promise<RunProposal>((resolve) => (resolveSecond = resolve)));

    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));
    await screen.findByRole("heading", { name: "Geschichte bestätigen" });

    await user.click(screen.getByRole("button", { name: "Neu generieren" }));

    expect(await screen.findByRole("button", { name: "Erstelle Vorschlag …" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Geschichte beginnen" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Zurück" })).toBeDisabled();

    resolveSecond(proposal);
    expect(await screen.findByRole("button", { name: "Neu generieren" })).toBeEnabled();
  });

  it("Bestätigen: shows the error and keeps the current proposal when 'Neu generieren' fails", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun")
      .mockResolvedValueOnce(proposal)
      .mockRejectedValueOnce(new ApiError(502, { error: "llm_failed", detail: "Modell nicht erreichbar." }));

    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));
    await screen.findByRole("heading", { name: "Geschichte bestätigen" });

    await user.click(screen.getByRole("button", { name: "Neu generieren" }));

    expect(await screen.findByText("Fehler: Modell nicht erreichbar.")).toBeInTheDocument();
    expect(screen.getByText("Der Regen hatte die Spuren fast fortgespült.")).toBeInTheDocument();
  });

  it("shows the tooling-error message and stays on Stil when creating the proposal fails for a non-backend reason", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun").mockRejectedValue(new Error("boom"));
    vi.spyOn(client, "reportFrontendError").mockResolvedValue(undefined);

    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);

    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));

    expect(
      await screen.findByText(
        "Ein technischer Fehler ist aufgetreten und wurde protokolliert. Bitte versuche es erneut.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Erzählstil" })).toBeInTheDocument();
  });

  it("shows the backend's own message when confirming/starting the run fails with a typed API error", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun").mockResolvedValue(proposal);
    vi.spyOn(client, "confirmRun").mockRejectedValue(
      new ApiError(422, { error: "domain_validation_failed", detail: "Ungültige Auswahl." }),
    );

    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));
    await screen.findByRole("heading", { name: "Geschichte bestätigen" });

    await user.click(screen.getByRole("button", { name: "Geschichte beginnen" }));

    expect(await screen.findByText("Fehler: Ungültige Auswahl.")).toBeInTheDocument();
  });

  it("shows the session-expired message with a re-login action on a 401", async () => {
    vi.spyOn(client, "fetchPromptProfileCatalog").mockResolvedValue(catalog);
    vi.spyOn(client, "proposeRun").mockResolvedValue(proposal);
    vi.spyOn(client, "confirmRun").mockRejectedValue(
      new ApiError(401, { error: "unauthorized", detail: "Token abgelaufen." }),
    );

    const user = userEvent.setup();
    renderWizard();
    await screen.findByRole("button", { name: "Dark Fantasy" });
    await fillWeltStep(user);
    await fillFigurStep(user);
    await user.click(screen.getByRole("button", { name: "Vorschlag erstellen" }));
    await screen.findByRole("heading", { name: "Geschichte bestätigen" });

    await user.click(screen.getByRole("button", { name: "Geschichte beginnen" }));

    expect(
      await screen.findByText("Du wurdest ausgeloggt, bitte melde dich erneut an."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Neu anmelden" })).toBeInTheDocument();
  });
});
