import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MainQuestFields } from "../../../../../src/components/MainQuestFields/MainQuestFields";
import { hasQuestTexts } from "../../../../../src/components/MainQuestFields/questTexts";

const QUEST = { title: "Turm", description: "Nach oben.", stages: [{ text: "Oben stehen", target: 1 }] };

afterEach(cleanup);

describe("MainQuestFields", () => {
  it("shows the quest and reports each change", () => {
    const onTextChange = vi.fn();
    const onStagesChange = vi.fn();
    render(<MainQuestFields quest={QUEST} onTextChange={onTextChange} onStagesChange={onStagesChange} />);

    expect(screen.getByLabelText("Titel")).toHaveValue("Turm");
    expect(screen.getByLabelText("Titel")).toHaveAttribute("maxlength", "120");
    expect(screen.getByLabelText("Worum es geht")).toHaveAttribute("maxlength", "1000");
    fireEvent.change(screen.getByLabelText("Titel"), { target: { value: "Keller" } });
    fireEvent.change(screen.getByLabelText("Worum es geht"), { target: { value: "Runter." } });
    fireEvent.change(screen.getByLabelText("Etappe 1"), { target: { value: "Unten" } });

    expect(onTextChange.mock.calls).toEqual([
      ["title", "Keller"],
      ["description", "Runter."],
    ]);
    expect(onStagesChange).toHaveBeenCalledWith([{ text: "Unten", target: 1 }]);
  });
});

describe("hasQuestTexts", () => {
  it.each([
    [QUEST, true],
    [{ ...QUEST, title: " " }, false],
    [{ ...QUEST, description: "" }, false],
    [{ ...QUEST, stages: [{ text: "  ", target: 1 }] }, false],
  ])("%o is complete: %s", (quest, complete) => {
    expect(hasQuestTexts(quest)).toBe(complete);
  });
});
