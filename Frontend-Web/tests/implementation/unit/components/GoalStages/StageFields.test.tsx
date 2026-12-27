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
      blank={() => ({ text: "", target: 1 })}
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
  it("changes the text and the target of a stage", async () => {
    const stages = setup();

    await userEvent.clear(screen.getByLabelText("Etappe 1"));
    await userEvent.type(screen.getByLabelText("Etappe 1"), "Siegel");
    await userEvent.selectOptions(screen.getByLabelText("Anzahl für Etappe 1"), "3");

    expect(stages()).toEqual([{ text: "Siegel", target: 3 }]);
  });

  it("adds up to three stages and keeps at least one", async () => {
    const stages = setup();
    expect(screen.queryByRole("button", { name: /entfernen/ })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Etappe ergänzen" }));
    await userEvent.click(screen.getByRole("button", { name: "Etappe ergänzen" }));

    expect(stages()).toHaveLength(3);
    expect(screen.queryByRole("button", { name: "Etappe ergänzen" })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Etappe 1 entfernen" }));

    expect(stages()).toEqual([
      { text: "", target: 1 },
      { text: "", target: 1 },
    ]);
  });
});
