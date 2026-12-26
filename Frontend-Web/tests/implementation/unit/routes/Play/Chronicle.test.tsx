import { render, screen } from "@testing-library/react";
import { createRef } from "react";
import { describe, expect, it } from "vitest";
import { Chronicle } from "../../../../../src/routes/Play/Chronicle";

const segment = (sequence: number, text: string) => ({
  from_sequence: sequence,
  through_sequence: sequence,
  text,
  based_on_revision: sequence,
});

describe("Chronicle", () => {
  it("shows every segment in order in the scrolling feed", () => {
    const ref = createRef<HTMLDivElement>();
    render(<Chronicle summaries={[segment(1, "Eins."), segment(2, "Zwei.")]} feedRef={ref} />);
    expect(ref.current).toHaveClass("play-story-feed");
    expect(ref.current?.textContent).toBe("Eins.Zwei.");
  });

  it("says when there is nothing yet", () => {
    render(<Chronicle summaries={[]} feedRef={createRef<HTMLDivElement>()} />);
    expect(screen.getByText(/./)).toHaveClass("play-status");
  });
});
