import { describe, expect, it } from "vitest";
import type { StoryState, StoryTurn } from "../../../../../src/api/types";
import { placeOpenPrompt, storyPassages } from "../../../../../src/features/play/passages";

function turn(sequence: number, player_input: string | null): StoryTurn {
  return {
    id: `turn-${sequence}`,
    sequence,
    player_input,
    narration: `Text ${sequence}`,
    based_on_revision: sequence,
    resulting_revision: sequence + 1,
    completed_at: "2026-09-10T00:00:00Z",
  };
}

function story(turns: StoryTurn[], opening: string | null = "Es regnet."): StoryState {
  return {
    turns,
    summaries: [],
    current_turn_sequence: turns.length,
    initialization:
      opening === null ? null : { prompt: "Ein Brief.", narration: opening, completed_at: "2026-09-09T00:00:00Z" },
  };
}

const shape = (state: StoryState) =>
  storyPassages(state).map((passage) => [passage.input, passage.sections.map((section) => section.sequence)]);

describe("storyPassages", () => {
  it("starts a passage at the opening and at every input", () => {
    expect(shape(story([turn(1, "Ich gehe."), turn(2, "Ich warte.")]))).toEqual([
      [null, [0]],
      ["Ich gehe.", [1]],
      ["Ich warte.", [2]],
    ]);
  });

  it("appends every turn without input to the passage before it", () => {
    expect(shape(story([turn(1, "Ich gehe."), turn(2, null), turn(3, null), turn(4, "Ich warte.")]))).toEqual([
      [null, [0]],
      ["Ich gehe.", [1, 2, 3]],
      ["Ich warte.", [4]],
    ]);
  });

  it("continues the opening, which has no turn of its own", () => {
    const [opening] = storyPassages(story([turn(1, null)]));

    expect(opening.sections.map((section) => [section.sequence, section.narration, section.turn?.id])).toEqual([
      [0, "Es regnet.", undefined],
      [1, "Text 1", "turn-1"],
    ]);
  });

  it("starts with the first turn when there is no opening", () => {
    expect(shape(story([turn(1, null), turn(2, null)], null))).toEqual([[null, [1, 2]]]);
    expect(storyPassages(story([], null))).toEqual([]);
  });
});

describe("placeOpenPrompt", () => {
  const passages = [{ input: null, sections: [] }];
  const continued = { text: null, status: "pending" as const, error: null };
  const typed = { text: "Los.", status: "failed" as const, error: null };

  it("puts a turn without input into the box before it", () => {
    expect(placeOpenPrompt(passages, continued)).toEqual({ continuation: continued, separatePrompt: null });
  });

  it("lets every other open prompt stand on its own", () => {
    expect(placeOpenPrompt(passages, typed)).toEqual({ continuation: null, separatePrompt: typed });
    expect(placeOpenPrompt([], continued)).toEqual({ continuation: null, separatePrompt: continued });
    expect(placeOpenPrompt(passages, null)).toEqual({ continuation: null, separatePrompt: null });
  });
});
