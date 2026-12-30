import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { afterEach, describe, expect, it } from "vitest";
import type { MainQuestStage } from "../../../../../src/api/types";
import { StageFields } from "../../../../../src/components/GoalStages/StageFields";

function Harness({ initial, seen }: { initial: MainQuestStage[]; seen: (stages: MainQuestStage[]) => void }) {
  const [stages, setStages] = useState(initial);
  return (
    <StageFields
      stages={stages}
      onChange={(next) => {
        setStages(next);
        seen(next);
      }}
    />
  );
}

function setup(initial: MainQuestStage[] = [{ text: "Aufträge", target: 1 }]) {
  let last = initial;
  render(<Harness initial={initial} seen={(stages) => (last = stages)} />);
  return () => last;
}

afterEach(cleanup);

describe("StageFields", () => {
  it("shows the whole text, which cannot be changed", () => {
    const long = "Den Reaktor stabilisieren ".repeat(7).trim();
    setup([{ text: long, target: 1 }]);

    expect(screen.getByText("Etappe 1")).toBeInTheDocument();
    expect(screen.getByText(long)).toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Etappe ergänzen" })).not.toBeInTheDocument();
  });

  it("changes the target of a stage", async () => {
    const stages = setup();

    await userEvent.selectOptions(screen.getByLabelText("Anzahl für Etappe 1"), "3");

    expect(stages()).toEqual([{ text: "Aufträge", target: 3 }]);
  });

  it("removes stages and keeps at least one", async () => {
    const stages = setup([
      { text: "Aufträge", target: 1 },
      { text: "Siegel", target: 2 },
    ]);

    await userEvent.click(screen.getByRole("button", { name: "Etappe 1 entfernen" }));

    expect(stages()).toEqual([{ text: "Siegel", target: 2 }]);
    expect(screen.queryByRole("button", { name: /entfernen/ })).not.toBeInTheDocument();
  });
});
