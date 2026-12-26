import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createRef } from "react";
import { Provider } from "react-redux";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../api/apiSlice";
import * as client from "../../api/client";
import type { StoryState, StoryTurn } from "../../api/types";
import { TextFeed } from "./TextFeed";

const turn = (sequence: number, input: string | null) =>
  ({ id: `turn-${sequence}`, sequence, player_input: input, narration: `Abschnitt ${sequence}.` }) as StoryTurn;

const story = {
  initialization: { narration: "Anfang." },
  turns: [turn(1, "Ich gehe."), turn(2, null)],
} as StoryState;

describe("TextFeed", () => {
  beforeEach(() => {
    vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: false, turn_window: null });
  });
  afterEach(() => vi.restoreAllMocks());

  it("shows the opening, each turn with its input, the tail, and retells a turn", async () => {
    const replay = vi.fn();
    const ref = createRef<HTMLDivElement>();
    const store = configureStore({
      reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
      middleware: (getDefault) => getDefault().concat(apiSlice.middleware),
    });
    render(
      <Provider store={store}>
        <TextFeed
          runId="r"
          story={story}
          feedRef={ref}
          onScroll={vi.fn()}
          replayTurn={(item) => (item.sequence === 2 ? () => replay(item.sequence) : undefined)}
          tail={<p>Offen.</p>}
        />
      </Provider>,
    );

    expect(ref.current?.textContent).toBe("Anfang.Du: Ich gehe.Abschnitt 1.Abschnitt 2.Offen.");
    expect(ref.current?.querySelectorAll("[data-turn]")).toHaveLength(3);
    await userEvent.click(screen.getByRole("button", { name: "Ab hier neu erzählen" }));
    expect(replay).toHaveBeenCalledWith(2);
  });
});
