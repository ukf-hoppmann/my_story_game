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
    ...patch,
  };
}

const IDLE: GoalsViewProps["actions"] = { pending: null, feedback: null, run: vi.fn() };

function render(patch: Partial<GoalsViewProps> = {}) {
  renderView(<GoalsView goals={[goal()]} trackingOff={false} turnRunning={false} actions={IDLE} {...patch} />);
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

  it("announces the next main quest when none is open", () => {
    render({ goals: [] });

    expect(openQuest()).toHaveTextContent("Mit dem nächsten Zug bekommst du eine neue Hauptquest.");
  });

  it("says that none is derived while the world is not tracked", () => {
    render({ goals: [], trackingOff: true });

    expect(openQuest()).toHaveTextContent("Solange das Welt-Tracking aus ist, entsteht keine neue Hauptquest.");
    expect(openQuest()).not.toHaveTextContent("Mit dem nächsten Zug");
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
    render({ actions: { ...IDLE, feedback: { goalId: "g1", result: { outcome: "open", quote: null } } } });

    expect(within(openQuest()).getByRole("status")).toHaveTextContent("Die Quest ist noch offen.");
  });

  it.each([
    ["completed", "Die Quest ist erledigt."],
    ["failed", "Die Quest ist gescheitert."],
  ] as const)("keeps the result „%s“ and its passage with the ended quest", (outcome, sentence) => {
    const feedback = { goalId: "done", result: { outcome, quote: "Er hält das Siegel hoch." } };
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
