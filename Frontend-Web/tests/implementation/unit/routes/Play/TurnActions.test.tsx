import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import type { StoryTurn } from "../../../../../src/api/types";
import { LineReplayButton, PassageActions, TurnActions, type ReplayTurn } from "../../../../../src/routes/Play/TurnActions";

function renderWithStore(children: ReactNode) {
  vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: false, turn_window: null });
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefault) => getDefault().concat(apiSlice.middleware),
  });
  render(<Provider store={store}>{children}</Provider>);
}

const show = (onReplay?: () => void) => renderWithStore(<TurnActions runId="r" turn={1} onReplay={onReplay} />);

const turn = (sequence: number) => ({ id: `turn-${sequence}`, sequence }) as StoryTurn;
const section = (sequence: number) => ({ sequence, narration: "", turn: turn(sequence) });
const passage = { input: null, sections: [section(1), section(2)] };

describe("TurnActions", () => {
  afterEach(() => vi.restoreAllMocks());

  it("offers retelling the turn", async () => {
    const onReplay = vi.fn();
    show(onReplay);
    await userEvent.click(screen.getByRole("button", { name: "Ab hier neu erzählen" }));
    expect(onReplay).toHaveBeenCalledTimes(1);
  });

  it("offers nothing to retell without a handler", () => {
    show();
    expect(screen.queryByRole("button", { name: "Ab hier neu erzählen" })).not.toBeInTheDocument();
  });
});

describe("PassageActions", () => {
  afterEach(() => vi.restoreAllMocks());

  it("retells the newest text of the box", async () => {
    const retold = vi.fn();
    const replayTurn: ReplayTurn = (item) => () => retold(item.sequence);
    renderWithStore(<PassageActions runId="r" passage={passage} replayTurn={replayTurn} />);
    await userEvent.click(screen.getByRole("button", { name: "Ab hier neu erzählen" }));
    expect(retold).toHaveBeenCalledWith(2);
  });

  it("retries a failed continuation instead", async () => {
    const retry = vi.fn();
    renderWithStore(<PassageActions runId="r" passage={passage} replayTurn={() => vi.fn()} retryFailed={retry} />);
    await userEvent.click(screen.getByRole("button", { name: "Ab hier neu erzählen" }));
    expect(retry).toHaveBeenCalledTimes(1);
  });
});

describe("LineReplayButton", () => {
  it("retells the text above the line", async () => {
    const retold = vi.fn();
    render(<LineReplayButton section={section(1)} replayTurn={(item) => () => retold(item.sequence)} />);
    await userEvent.click(screen.getByRole("button", { name: "Abschnitt darüber neu erzählen" }));
    expect(retold).toHaveBeenCalledWith(1);
  });

  it("offers nothing for the opening or where retelling is not allowed", () => {
    render(
      <>
        <LineReplayButton section={{ sequence: 0, narration: "", turn: null }} replayTurn={() => vi.fn()} />
        <LineReplayButton section={section(1)} replayTurn={() => undefined} />
      </>,
    );
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});
