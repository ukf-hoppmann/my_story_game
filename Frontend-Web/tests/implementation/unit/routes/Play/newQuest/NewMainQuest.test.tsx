import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Goal } from "../../../../../../src/api/types";
import { NewMainQuest } from "../../../../../../src/routes/Play/newQuest/NewMainQuest";
import { QuestEndCard } from "../../../../../../src/routes/Play/newQuest/QuestEndCard";
import type { NewMainQuestState } from "../../../../../../src/routes/Play/newQuest/useNewMainQuest";

const QUEST = { title: "Turm", description: "Nach oben.", stages: [{ text: "Oben stehen", target: 1 }] };

function controller(patch: Partial<NewMainQuestState> = {}): NewMainQuestState {
  return {
    quest: null,
    pending: null,
    error: null,
    propose: vi.fn(),
    change: vi.fn(),
    cancel: vi.fn(),
    start: vi.fn(),
    ...patch,
  };
}

const button = (name: string) => screen.getByRole("button", { name });
const buttons = () => screen.queryAllByRole("button").map((element) => element.textContent);

afterEach(cleanup);

describe("NewMainQuest", () => {
  it("offers to start one", async () => {
    const state = controller();
    render(<NewMainQuest controller={state} />);

    await userEvent.click(button("Neue Hauptquest starten"));

    expect(state.propose).toHaveBeenCalled();
    expect(screen.queryByLabelText("Titel")).not.toBeInTheDocument();
  });

  it("says that the model is thinking", () => {
    render(<NewMainQuest controller={controller({ pending: "propose" })} />);

    expect(screen.getByRole("status")).toHaveTextContent("Die KI überlegt sich eine Quest …");
    expect(button("Neue Hauptquest starten")).toBeDisabled();
  });

  it("offers to start, replace or drop a proposal", async () => {
    const state = controller({ quest: QUEST });
    render(<NewMainQuest controller={state} />);

    await userEvent.click(button("Starten"));
    await userEvent.click(button("Anderer Vorschlag"));
    await userEvent.click(button("Abbrechen"));

    expect(state.start).toHaveBeenCalled();
    expect(state.propose).toHaveBeenCalled();
    expect(state.cancel).toHaveBeenCalled();
    expect(screen.getByLabelText("Titel")).toHaveValue("Turm");
  });

  it("locks „Starten“ while a text is empty and says why", () => {
    render(<NewMainQuest controller={controller({ quest: { ...QUEST, title: " " } })} />);

    expect(button("Starten")).toBeDisabled();
    expect(button("Starten")).toHaveAccessibleDescription(/Gib der Hauptquest einen Titel/);
    expect(button("Anderer Vorschlag")).toBeEnabled();
  });

  it("keeps the old proposal while another one is on its way", () => {
    render(<NewMainQuest controller={controller({ quest: QUEST, pending: "propose" })} />);

    expect(screen.getByLabelText("Titel")).toHaveValue("Turm");
    expect(button("Starten")).toBeDisabled();
    expect(button("Anderer Vorschlag")).toBeDisabled();
    expect(button("Abbrechen")).toBeEnabled();
  });

  it("is locked with a hint", () => {
    render(<NewMainQuest controller={controller()} lock="play.newQuest.locked.trackingOff" />);

    expect(button("Neue Hauptquest starten")).toBeDisabled();
    expect(button("Neue Hauptquest starten")).toHaveAccessibleDescription(
      "Solange das Welt-Tracking aus ist, kannst du keine neue Hauptquest starten.",
    );
  });

  it.each([
    ["turn_in_progress", "Es wird gerade erzählt."],
    ["revision_conflict", "Das Spiel wurde inzwischen geändert."],
    ["quests_disabled", "Quests sind für dieses Spiel ausgeschaltet."],
    ["main_quest_already_open", "Es gibt schon eine offene Hauptquest."],
    ["world_tracking_disabled", "Solange das Welt-Tracking aus ist"],
    ["story_model_unavailable", "Das Modell hat nicht geantwortet."],
    ["goal_stages_invalid", "So sind die Etappen nicht möglich."],
  ])("explains %s", (code, text) => {
    render(<NewMainQuest controller={controller({ error: { status: 409, code, message: "roh" } })} />);

    expect(screen.getByRole("alert")).toHaveTextContent(text);
  });
});

function ended(status: "completed" | "failed"): Goal {
  return { id: "g1", kind: "main", title: "Den Kurier finden", status, ended_at: 4 } as Goal;
}

describe("QuestEndCard", () => {
  it.each([
    ["completed", "Hauptquest erledigt: Den Kurier finden"],
    ["failed", "Hauptquest gescheitert: Den Kurier finden"],
  ] as const)("says that the quest is %s and offers the next", (status, title) => {
    render(<QuestEndCard goal={ended(status)} trackingOff={false} controller={controller()} />);

    expect(screen.getByRole("heading", { name: title })).toBeInTheDocument();
    expect(screen.getByText("Spiel einfach weiter oder starte eine neue.")).toBeInTheDocument();
    expect(buttons()).toEqual(["Neue Hauptquest starten"]);
  });

  it("only gives the hint while the world is not tracked", () => {
    render(<QuestEndCard goal={ended("failed")} trackingOff controller={controller()} />);

    expect(screen.getByText(/Solange das Welt-Tracking aus ist/)).toBeInTheDocument();
    expect(screen.queryByText("Spiel einfach weiter oder starte eine neue.")).not.toBeInTheDocument();
    expect(buttons()).toEqual([]);
  });
});
