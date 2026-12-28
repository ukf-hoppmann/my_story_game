import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Fact, Goal, WorldEntity } from "../../../../../src/api/types";
import { CharactersPanel, FactsPanel, GoalsPanel } from "../../../../../src/routes/Play/SidebarPanels";

describe("GoalsPanel", () => {
  it("shows an empty state when there are no goals", () => {
    render(<GoalsPanel goals={[]} />);

    expect(screen.getByText("Gerade keine Hauptquest. Unter „Ziele“ kannst du eine starten.")).toBeInTheDocument();
  });

  it("renders title, description and status without a progress bar", () => {
    const goals: Goal[] = [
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
    ];
    render(<GoalsPanel goals={goals} />);

    expect(screen.getByText("Finde den verschwundenen Kurier")).toBeInTheDocument();
    expect(screen.getByText("Die Spur beginnt am Marktplatz.")).toBeInTheDocument();
    expect(screen.getByText("Offen")).toBeInTheDocument();
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
  });
});

describe("GoalsPanel with several goals", () => {
  const goal = (patch: Partial<Goal>): Goal => ({
    id: "goal",
    kind: "main",
    title: "",
    description: "",
    status: "open",
    owner_entity_ids: [],
    started_at: null,
    ended_at: null,
    stages: [{ text: "Etappe", target: 1, entries: [] }],
    ...patch,
  });

  it("shows the open main quest only", () => {
    render(
      <GoalsPanel
        goals={[
          goal({ id: "a", title: "Alte Quest", status: "completed", ended_at: 3 }),
          goal({ id: "b", title: "Nebenbei", kind: "side" }),
          goal({ id: "c", title: "Den Bruder finden" }),
        ]}
      />,
    );

    expect(screen.getByText("Den Bruder finden")).toBeInTheDocument();
    expect(screen.queryByText("Alte Quest")).not.toBeInTheDocument();
    expect(screen.queryByText("Nebenbei")).not.toBeInTheDocument();
  });

  it("shows the hint when no main quest is open", () => {
    render(<GoalsPanel goals={[goal({ title: "Aufgegeben", status: "abandoned", ended_at: 2 })]} />);

    expect(screen.getByText("Gerade keine Hauptquest. Unter „Ziele“ kannst du eine starten.")).toBeInTheDocument();
  });
});

describe("FactsPanel", () => {
  it("shows an empty state when there are no facts", () => {
    render(<FactsPanel facts={[]} />);

    expect(screen.getByText("Noch nichts über die Welt bekannt.")).toBeInTheDocument();
  });

  it("renders full fact sentences, not truncated labels", () => {
    const facts: Fact[] = [
      {
        id: "fact-1",
        statement: "Der Regen hat die meisten Spuren auf dem Marktplatz fortgespült.",
        visibility: { scope: "public", actor_id: null },
        subject_id: null,
      },
    ];
    render(<FactsPanel facts={facts} />);

    expect(
      screen.getByText("Der Regen hat die meisten Spuren auf dem Marktplatz fortgespült."),
    ).toBeInTheDocument();
  });
});

describe("CharactersPanel", () => {
  it("shows an empty state when there are no characters", () => {
    render(<CharactersPanel entities={[]} />);

    expect(screen.getByText("Noch keine Figuren bekannt.")).toBeInTheDocument();
  });

  it("ignores non-character entities and shows name, role and description", () => {
    const entities: WorldEntity[] = [
      {
        id: "char-1",
        kind: "character",
        label: "Bran",
        description: "Wirkt besorgt, sagt aber wenig.",
        actor: { role: "npc" },
        conditions: [],
        aliases: [],
      },
      {
        id: "item-1",
        kind: "item",
        label: "Laterne",
        description: "",
        actor: null,
        conditions: [],
        aliases: [],
      },
    ];
    render(<CharactersPanel entities={entities} />);

    expect(screen.getByText("Bran")).toBeInTheDocument();
    expect(screen.getByText("NPC")).toBeInTheDocument();
    expect(screen.getByText("Wirkt besorgt, sagt aber wenig.")).toBeInTheDocument();
    expect(screen.queryByText("Laterne")).not.toBeInTheDocument();
  });

  it("omits the role badge when the entity has no actor profile", () => {
    const entities: WorldEntity[] = [
      { id: "char-1", kind: "character", label: "Unbekannter", description: "", actor: null, conditions: [], aliases: [] },
    ];
    render(<CharactersPanel entities={entities} />);

    expect(screen.getByText("Unbekannter")).toBeInTheDocument();
    expect(screen.queryByText("NPC")).not.toBeInTheDocument();
    expect(screen.queryByText("Spieler")).not.toBeInTheDocument();
  });
});

describe("GoalsPanel with stages", () => {
  const quest = (stages: Goal["stages"]): Goal => ({
    id: "g",
    kind: "main",
    title: "Vertrauen gewinnen",
    description: "Er vertraut dir.",
    status: "open",
    owner_entity_ids: [],
    started_at: null,
    ended_at: null,
    stages,
  });

  it("shows each stage with how far it is", () => {
    render(
      <GoalsPanel
        goals={[
          quest([
            { text: "Aufträge", target: 3, entries: [{ name: "Zaun", counted_at: 1 }] },
            { text: "Geleit", target: 1, entries: [] },
          ]),
        ]}
      />,
    );

    expect(screen.getByText("Aufträge")).toBeInTheDocument();
    expect(screen.getByText("1 von 3")).toBeInTheDocument();
    expect(screen.getByText("0 von 1")).toBeInTheDocument();
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
  });

  it("shows no stages for a simple quest", () => {
    render(<GoalsPanel goals={[quest([{ text: "Schatz", target: 1, entries: [] }])]} />);

    expect(screen.queryByText("0 von 1")).not.toBeInTheDocument();
    expect(screen.queryByText("Schatz")).not.toBeInTheDocument();
  });
});
