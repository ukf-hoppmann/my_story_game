import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Goal } from "../../../../../../src/api/types";
import { GoalsView } from "../../../../../../src/routes/Play/Goals/GoalsView";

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

const openQuest = () => screen.getByRole("region", { name: "Hauptquest" });

afterEach(cleanup);

describe("GoalsView", () => {
  it("shows the open main quest with since when it runs", () => {
    render(<GoalsView goals={[goal({ started_at: 3 })]} trackingOff={false} />);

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
    render(<GoalsView goals={goals} trackingOff={false} />);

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
    render(<GoalsView goals={[]} trackingOff={false} />);

    expect(openQuest()).toHaveTextContent("Mit dem nächsten Zug bekommst du eine neue Hauptquest.");
  });

  it("says that none is derived while the world is not tracked", () => {
    render(<GoalsView goals={[]} trackingOff />);

    expect(openQuest()).toHaveTextContent("Solange das Welt-Tracking aus ist, entsteht keine neue Hauptquest.");
    expect(openQuest()).not.toHaveTextContent("Mit dem nächsten Zug");
  });

  it("says since the opening for a quest without a first turn", () => {
    render(<GoalsView goals={[goal()]} trackingOff={false} />);

    expect(openQuest()).toHaveTextContent("seit der Eröffnung");
  });
});
