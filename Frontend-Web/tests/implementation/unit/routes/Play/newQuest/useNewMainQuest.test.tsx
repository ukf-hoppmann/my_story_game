import { configureStore } from "@reduxjs/toolkit";
import { act, cleanup, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../../src/api/apiSlice";
import * as client from "../../../../../../src/api/client";
import { ApiError } from "../../../../../../src/api/client";
import type { GameState, MainQuest } from "../../../../../../src/api/types";
import { useNewMainQuest } from "../../../../../../src/routes/Play/newQuest/useNewMainQuest";

const quest = (title: string): MainQuest => ({ title, description: "D", stages: [{ text: "E", target: 1 }] });

function render(revision = 3) {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  return renderHook((props: { revision: number }) => useNewMainQuest({ runId: "run-1", ...props }), {
    initialProps: { revision },
    wrapper: ({ children }: { children: ReactNode }) => <Provider store={store}>{children}</Provider>,
  });
}

/** A proposal call the test answers itself. */
function held() {
  let answer!: (value: MainQuest) => void;
  const spy = vi
    .spyOn(client, "proposeMainQuest")
    .mockImplementation(() => new Promise((resolve) => (answer = resolve)));
  return { spy, answer: (value: MainQuest) => act(async () => answer(value)) };
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("useNewMainQuest", () => {
  it("proposes, keeps the old one while asking for another and sends what was rejected", async () => {
    const { spy, answer } = held();
    const { result } = render();

    act(() => result.current.propose());
    expect(result.current.pending).toBe("propose");
    expect(result.current.quest).toBeNull();
    await answer(quest("Erste"));
    expect(result.current.pending).toBeNull();
    expect(result.current.quest).toEqual(quest("Erste"));

    act(() => result.current.change({ title: "Meine" }));
    act(() => result.current.propose());
    expect(result.current.quest?.title).toBe("Meine");
    await answer(quest("Zweite"));
    expect(result.current.quest).toEqual(quest("Zweite"));
    act(() => result.current.propose());

    expect(spy.mock.calls.map(([, body]) => body)).toEqual([
      { base_revision: 3, rejected_titles: [] },
      // The titles as the model gave them, not as the player changed them.
      { base_revision: 3, rejected_titles: ["Erste"] },
      { base_revision: 3, rejected_titles: ["Erste", "Zweite"] },
    ]);
  });

  it("forgets the proposal on cancel, and an answer that comes later", async () => {
    const { spy, answer } = held();
    const { result } = render();
    act(() => result.current.propose());
    await answer(quest("Erste"));
    act(() => result.current.propose());

    act(() => result.current.cancel());
    await answer(quest("Spät"));

    expect(result.current.quest).toBeNull();
    expect(result.current.pending).toBeNull();
    act(() => result.current.propose());
    expect(spy.mock.calls.at(-1)?.[1].rejected_titles).toEqual([]);
  });

  it("drops the proposal once the game moves on", async () => {
    vi.spyOn(client, "proposeMainQuest").mockResolvedValue(quest("Erste"));
    const { result, rerender } = render();
    await act(async () => result.current.propose());

    rerender({ revision: 4 });

    expect(result.current.quest).toBeNull();
  });

  it("starts the changed quest and stays locked until the run is reloaded", async () => {
    vi.spyOn(client, "proposeMainQuest").mockResolvedValue(quest("Erste"));
    const start = vi.spyOn(client, "startMainQuest").mockResolvedValue({} as GameState);
    const { result, rerender } = render();
    await act(async () => result.current.propose());
    act(() => result.current.change({ title: "Meine" }));

    await act(async () => result.current.start());

    expect(start).toHaveBeenCalledWith("run-1", { base_revision: 3, ...quest("Meine") });
    expect(result.current.pending).toBe("start");
    rerender({ revision: 4 });
    expect(result.current.quest).toBeNull();
    expect(result.current.pending).toBeNull();
  });

  it.each([
    ["story_model_unavailable", 502, false],
    // The reload after a conflict moves the revision by itself; the reason must stay readable.
    ["revision_conflict", 409, true],
  ])("shows %s and keeps the old proposal (HTTP %i), kept at the next revision: %s", async (code, status, kept) => {
    const propose = vi.spyOn(client, "proposeMainQuest").mockResolvedValueOnce(quest("Erste"));
    const { result, rerender } = render();
    await act(async () => result.current.propose());
    propose.mockRejectedValue(new ApiError(status, { error: code, detail: "nein" }));

    await act(async () => result.current.propose());

    expect(result.current.error).toMatchObject({ code });
    expect(result.current.quest?.title).toBe("Erste");
    rerender({ revision: 4 });
    expect(result.current.error !== null).toBe(kept);
  });

  it("shows a refused start and allows to try again", async () => {
    vi.spyOn(client, "proposeMainQuest").mockResolvedValue(quest("Erste"));
    vi.spyOn(client, "startMainQuest").mockRejectedValue(
      new ApiError(409, { error: "turn_in_progress", detail: "läuft" }),
    );
    const { result } = render();
    await act(async () => result.current.propose());

    await act(async () => result.current.start());

    expect(result.current.error).toMatchObject({ code: "turn_in_progress" });
    expect(result.current.pending).toBeNull();
    expect(result.current.quest).not.toBeNull();
  });
});
