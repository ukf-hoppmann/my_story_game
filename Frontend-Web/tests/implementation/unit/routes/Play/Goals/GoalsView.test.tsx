import { cleanup, render as renderView, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Goal } from "../../../../../../src/api/types";
import { GoalsView, type GoalsViewProps } from "../../../../../../src/routes/Play/Goals/GoalsView";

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

const IDLE: GoalsViewProps["actions"] = {
  pending: null,
  feedback: null,
  run: vi.fn(),
  saveStages: vi.fn().mockResolvedValue(true),
  removeEntry: vi.fn(),
};

const NEW_QUEST: GoalsViewProps["newQuest"] = {
  quest: null,
  pending: null,
  error: null,
  propose: vi.fn(),
  change: vi.fn(),
  cancel: vi.fn(),
  start: vi.fn(),
};

function render(patch: Partial<GoalsViewProps> = {}) {
  renderView(
    <GoalsView
      goals={[goal()]}
      trackingOff={false}
      turnRunning={false}
      actions={IDLE}
      newQuest={NEW_QUEST}
      {...patch}
    />,
  );
}

const button = (name: string) => screen.getByRole("button", { name });
const ENDED = goal({ id: "done", title: "Das Siegel holen", status: "completed", ended_at: 4 });

const openQuest = () => screen.getByRole("region", { name: "Hauptquest" });

afterEach(cleanup);

describe("GoalsView", () => {
  it("shows the open main quest with since when it runs", () => {
    render({ goals: [goal({ started_at: 3 })] });

    expect(screen.getByRole("heading", { name: "Ziele" })).toBeInTheDocument();
    expect(within(openQuest()).getByRole("heading", { name: "Den Kurier finden" })).toBeInTheDocument();
    expect(openQuest()).toHaveTextContent("Finde ihn und bring die Botschaft zurück.");
    expect(openQuest()).toHaveTextContent("seit Zug 3");
    expect(openQuest()).toHaveTextContent("Offen");
    expect(screen.queryByRole("region", { name: "Beendet" })).not.toBeInTheDocument();
  });

  it("lists the ended goals newest first with status, begin and end", () => {
    const goals = [
      goal({ id: "old", title: "Das Siegel holen", status: "completed", ended_at: 4 }),
      goal({ id: "new", title: "Bran befreien", status: "abandoned", started_at: 5, ended_at: 12 }),
      goal({ id: "open", title: "Den Verräter entlarven", started_at: 13 }),
    ];
    render({ goals });

    const [first, second] = within(screen.getByRole("region", { name: "Beendet" })).getAllByRole("listitem");
    expect(first).toHaveTextContent("Bran befreien");
    expect(first).toHaveTextContent("Aufgegeben");
    expect(first).toHaveTextContent("Zug 5 bis 12");
    expect(second).toHaveTextContent("Das Siegel holen");
    expect(second).toHaveTextContent("Erledigt");
    expect(second).toHaveTextContent("Eröffnung bis Zug 4");
    expect(openQuest()).toHaveTextContent("seit Zug 13");
  });

  it("offers a new main quest when none is open", () => {
    render({ goals: [] });

    expect(openQuest()).toHaveTextContent("Gerade hast du keine Hauptquest.");
    expect(button("Neue Hauptquest starten")).toBeEnabled();
  });

  it.each([
    [{ trackingOff: true }, "Solange das Welt-Tracking aus ist, kannst du keine neue Hauptquest starten."],
    [{ turnRunning: true }, "Während erzählt wird, ist hier alles gesperrt."],
  ])("locks the new quest with a hint: %o", (patch, hint) => {
    render({ goals: [], ...patch });

    expect(button("Neue Hauptquest starten")).toBeDisabled();
    expect(button("Neue Hauptquest starten")).toHaveAccessibleDescription(hint);
  });

  it("offers none while a main quest is open", () => {
    render();

    expect(screen.queryByRole("button", { name: "Neue Hauptquest starten" })).not.toBeInTheDocument();
  });

  it("says since the opening for a quest without a first turn", () => {
    render();

    expect(openQuest()).toHaveTextContent("seit der Eröffnung");
  });

  it("hands a click to the actions with the goal", async () => {
    const run = vi.fn();
    render({ actions: { ...IDLE, run } });

    await userEvent.click(button("Noch mal prüfen"));
    await userEvent.click(button("Aufgeben"));

    expect(run.mock.calls).toEqual([
      ["check", goal()],
      ["abandon", goal()],
    ]);
  });

  it("locks every button while a turn runs and says so once", () => {
    render({ goals: [goal(), ENDED], turnRunning: true });

    for (const name of ["Noch mal prüfen", "Aufgeben", "Wieder öffnen"]) {
      expect(button(name)).toBeDisabled();
      expect(button(name)).toHaveAccessibleDescription("Während erzählt wird, ist hier alles gesperrt.");
    }
    expect(screen.getAllByText("Während erzählt wird, ist hier alles gesperrt.")).toHaveLength(1);
  });

  it("locks the check while the world is not tracked and says why", () => {
    render({ trackingOff: true });

    expect(button("Noch mal prüfen")).toBeDisabled();
    expect(button("Noch mal prüfen")).toHaveAccessibleDescription("Ohne Welt-Tracking lässt sich nichts prüfen.");
    expect(button("Aufgeben")).toBeEnabled();
  });

  it("locks reopening while another main quest is open and says why once", () => {
    const other = goal({ id: "other", status: "failed", ended_at: 2 });
    render({ goals: [goal(), ENDED, other] });

    const locked = screen.getAllByRole("button", { name: "Wieder öffnen" });
    expect(locked).toHaveLength(2);
    locked.forEach((entry) => expect(entry).toBeDisabled());
    expect(screen.getAllByText("Wieder öffnen geht erst, wenn keine Hauptquest offen ist.")).toHaveLength(1);
  });

  it("allows reopening when no quest is open", () => {
    render({ goals: [ENDED] });

    expect(button("Wieder öffnen")).toBeEnabled();
  });

  it("shows that a check runs and locks the other buttons", () => {
    render({ goals: [goal(), ENDED], actions: { ...IDLE, pending: { goalId: "g1", action: "check" } } });

    expect(button("Wird geprüft …")).toBeDisabled();
    expect(button("Aufgeben")).toBeDisabled();
    expect(button("Wieder öffnen")).toBeDisabled();
  });

  it("shows below the quest that it is still open", () => {
    render({ actions: { ...IDLE, feedback: { goalId: "g1", result: { outcome: "open", quote: null, counted: [] } } } });

    expect(within(openQuest()).getByRole("status")).toHaveTextContent("Nichts Neues. Die Quest ist noch offen.");
  });

  it.each([
    ["completed", "Die Quest ist erledigt."],
    ["failed", "Die Quest ist gescheitert."],
  ] as const)("keeps the result „%s“ and its passage with the ended quest", (outcome, sentence) => {
    const feedback = { goalId: "done", result: { outcome, quote: "Er hält das Siegel hoch.", counted: [] } };
    render({ goals: [ENDED], actions: { ...IDLE, feedback } });

    const entry = within(screen.getByRole("region", { name: "Beendet" })).getByRole("listitem");
    expect(within(entry).getByRole("status")).toHaveTextContent(sentence);
    expect(entry).toHaveTextContent("„Er hält das Siegel hoch.“");
  });

  it.each([
    ["goal_not_found", "Dieses Ziel gibt es nicht mehr."],
    ["turn_in_progress", "Es wird gerade erzählt. Versuch es, sobald der Abschnitt fertig ist."],
    ["revision_conflict", "Das Spiel wurde inzwischen geändert. Versuch es noch mal."],
    ["quests_disabled", "Quests sind für dieses Spiel ausgeschaltet."],
    ["goal_not_open", "Dieses Ziel ist nicht mehr offen."],
    ["goal_not_ended", "Dieses Ziel ist schon offen."],
    ["main_quest_already_open", "Es gibt schon eine offene Hauptquest."],
    ["world_tracking_disabled", "Ohne Welt-Tracking lässt sich nichts prüfen."],
    ["goal_nothing_to_check", "Seit Beginn der Quest gab es noch keinen Zug."],
    ["story_model_unavailable", "Das Modell hat nicht geantwortet. Versuch es später noch mal."],
  ])("explains the refusal %s below the goal", (code, text) => {
    const error = { status: 409, code, message: "backend detail" };
    render({ actions: { ...IDLE, feedback: { goalId: "g1", error } } });

    expect(within(openQuest()).getByRole("alert")).toHaveTextContent(text);
  });

  it("shows a refusal on top when its goal is gone", () => {
    const error = { status: 404, code: "goal_not_found", message: "weg" };
    render({ goals: [], actions: { ...IDLE, feedback: { goalId: "g1", error } } });

    expect(screen.getByRole("alert")).toHaveTextContent("Dieses Ziel gibt es nicht mehr.");
  });
});

const COUNTING = goal({
  stages: [
    { text: "Aufträge erledigen", target: 3, entries: [{ name: "Zaun repariert", counted_at: 2 }] },
    { text: "Geleit bekommen", target: 1, entries: [] },
  ],
});

describe("GoalsView with stages", () => {
  it("shows nothing about stages for a simple quest", () => {
    render();

    expect(openQuest()).not.toHaveTextContent("von 1");
    expect(screen.queryByRole("button", { name: /zählt nicht/ })).not.toBeInTheDocument();
    expect(button("Etappen ändern")).toBeEnabled();
  });

  it("shows each stage with what is counted and in which turn", () => {
    render({ goals: [COUNTING] });

    expect(openQuest()).toHaveTextContent("Aufträge erledigen");
    expect(openQuest()).toHaveTextContent("1 von 3");
    expect(openQuest()).toHaveTextContent("0 von 1");
    expect(openQuest()).toHaveTextContent("Zaun repariert (Zug 2)");
  });

  it("removes an entry by its positions", async () => {
    const removeEntry = vi.fn();
    render({ goals: [COUNTING], actions: { ...IDLE, removeEntry } });

    await userEvent.click(button("„Zaun repariert“ zählt nicht"));

    expect(removeEntry).toHaveBeenCalledWith(COUNTING, 0, 0);
  });

  it("offers no removal for an ended quest", () => {
    const ended = goal({
      id: "done",
      status: "abandoned",
      ended_at: 4,
      stages: COUNTING.stages,
    });
    render({ goals: [ended] });

    expect(screen.queryByRole("button", { name: /zählt nicht/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Etappen ändern" })).not.toBeInTheDocument();
    expect(screen.getByText("Zaun repariert (Zug 2)")).toBeInTheDocument();
  });

  it("locks changing and removing while a turn runs", () => {
    render({ goals: [COUNTING], turnRunning: true });

    expect(button("Etappen ändern")).toBeDisabled();
    expect(button("„Zaun repariert“ zählt nicht")).toBeDisabled();
  });

  it("saves the edited stages, keeping the positions, and closes the form", async () => {
    const saveStages = vi.fn().mockResolvedValue(true);
    render({ goals: [COUNTING], actions: { ...IDLE, saveStages } });

    await userEvent.click(button("Etappen ändern"));
    await userEvent.selectOptions(screen.getByLabelText("Anzahl für Etappe 1"), "2");
    await userEvent.click(button("Etappe 2 entfernen"));
    await userEvent.click(button("Etappe ergänzen"));
    await userEvent.type(screen.getByLabelText("Etappe 2"), "Danke sagen");
    await userEvent.click(button("Speichern"));

    expect(saveStages).toHaveBeenCalledWith(COUNTING, [
      { text: "Aufträge erledigen", target: 2, keeps: 0 },
      { text: "Danke sagen", target: 1, keeps: null },
    ]);
    expect(screen.queryByRole("button", { name: "Speichern" })).not.toBeInTheDocument();
  });

  it("keeps the form open when saving is refused", async () => {
    const saveStages = vi.fn().mockResolvedValue(false);
    render({ actions: { ...IDLE, saveStages } });

    await userEvent.click(button("Etappen ändern"));
    await userEvent.click(button("Speichern"));

    expect(button("Speichern")).toBeInTheDocument();
  });

  it("cannot save a stage without a text and can be cancelled", async () => {
    render();

    await userEvent.click(button("Etappen ändern"));
    await userEvent.clear(screen.getByLabelText("Etappe 1"));
    expect(button("Speichern")).toBeDisabled();

    await userEvent.click(button("Abbrechen"));
    expect(screen.queryByLabelText("Etappe 1")).not.toBeInTheDocument();
  });

  it("lists what a check counted with the passage", () => {
    const counted = [{ stage: 0, name: "Dach gedeckt", turn: 3, quote: "Es ist dicht." }];
    const feedback = { goalId: "g1", result: { outcome: "open" as const, quote: null, counted } };
    render({ goals: [COUNTING], actions: { ...IDLE, feedback } });

    const status = within(openQuest()).getByRole("status");
    expect(status).toHaveTextContent("Neu gezählt:");
    expect(status).toHaveTextContent("Dach gedeckt (Zug 3)");
    expect(status).toHaveTextContent("„Es ist dicht.“");
    expect(status).toHaveTextContent("Die Quest ist noch offen.");
    expect(status).not.toHaveTextContent("Nichts Neues");
  });

  it.each([
    ["goal_stages_invalid", "So sind die Etappen nicht möglich."],
    ["goal_stages_complete", "Damit wäre die Quest erledigt."],
    ["goal_entry_not_found", "Diesen Eintrag gibt es nicht mehr."],
  ])("explains the refusal %s", (code, text) => {
    const error = { status: 409, code, message: "backend detail" };
    render({ actions: { ...IDLE, feedback: { goalId: "g1", error } } });

    expect(within(openQuest()).getByRole("alert")).toHaveTextContent(text);
  });
});
