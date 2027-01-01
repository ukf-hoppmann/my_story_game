import { render, screen } from "@testing-library/react";
import { createRef } from "react";
import { describe, expect, it, vi } from "vitest";
import type { StoryState, StoryTurn } from "../../../../../src/api/types";
import { storyPassages } from "../../../../../src/features/play/passages";
import { TextFeed } from "../../../../../src/routes/Play/TextFeed";

const turn = (sequence: number, input: string | null) =>
  ({ id: `turn-${sequence}`, sequence, player_input: input, narration: `Abschnitt ${sequence}.` }) as StoryTurn;

const story = {
  initialization: { narration: "Anfang." },
  turns: [turn(1, "Ich gehe."), turn(2, null)],
} as StoryState;

describe("TextFeed", () => {
  it("shows the opening, each passage with its input and buttons, and the tail", () => {
    const ref = createRef<HTMLDivElement>();
    render(
      <TextFeed
        passages={storyPassages(story)}
        feedRef={ref}
        onScroll={vi.fn()}
        actions={(passage) => <span>[{passage.sections.length}]</span>}
        lineAction={(section) => <i>({section.sequence})</i>}
        tail={<p>Offen.</p>}
      />,
    );

    // The turn without input continues the box of turn 1, below a line.
    expect(ref.current?.textContent).toBe("Anfang.[1]Du: Ich gehe.Abschnitt 1.(1)Abschnitt 2.[2]Offen.");
    expect(ref.current?.querySelectorAll(".play-turn")).toHaveLength(2);
    expect([...(ref.current?.querySelectorAll("[data-turn]") ?? [])].map((node) => node.getAttribute("data-turn"))).toEqual(
      ["0", "1", "2"],
    );
  });

  it("shows a running continuation inside the last box only", () => {
    render(
      <TextFeed
        passages={storyPassages(story)}
        feedRef={createRef<HTMLDivElement>()}
        onScroll={vi.fn()}
        continuation={{ text: null, status: "pending", error: null }}
      />,
    );

    const boxes = document.querySelectorAll(".play-turn");
    expect(boxes[0].querySelector("[data-open-prompt]")).toBeNull();
    expect(boxes[1].querySelector("[data-open-prompt]")).toBeInTheDocument();
    expect(screen.getByRole("status")).toBeInTheDocument();
  });
});
