import { describe, expect, it } from "vitest";
import { hasStageTexts, showsCounting } from "../../../../../src/components/GoalStages/stages";

describe("showsCounting", () => {
  it("is false for the one stage with target one", () => {
    expect(showsCounting([{ text: "Den Schatz finden", target: 1 }])).toBe(false);
  });

  it("is true with a larger target or a further stage", () => {
    expect(showsCounting([{ text: "Siegel finden", target: 3 }])).toBe(true);
    expect(
      showsCounting([
        { text: "A", target: 1 },
        { text: "B", target: 1 },
      ]),
    ).toBe(true);
  });
});

describe("hasStageTexts", () => {
  it("needs a text in every stage", () => {
    expect(hasStageTexts([{ text: "A", target: 1 }])).toBe(true);
    expect(hasStageTexts([{ text: "A", target: 1 }, { text: "  ", target: 1 }])).toBe(false);
  });
});
