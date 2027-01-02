import { configureStore } from "@reduxjs/toolkit";
import { act, cleanup, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { Provider } from "react-redux";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import { ApiError } from "../../../../../src/api/client";
import type { GameState, Goal, GoalCheckResult } from "../../../../../src/api/types";
import { useGoalActions } from "../../../../../src/features/goals/useGoalActions";

const GOAL = { id: "g1", title: "Den Kurier finden" } as Goal;
const state = (revision: number) => ({ revision }) as GameState;

function render(revision = 3, options: { confirmAbandon?: (goal: Goal) => boolean } = {}) {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  return renderHook((props: { revision: number }) => useGoalActions({ runId: "run-1", ...options, ...props }), {
    initialProps: { revision },
    wrapper: ({ children }: { children: ReactNode }) => <Provider store={store}>{children}</Provider>,
  });
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("useGoalActions", () => {
  it("names the running check and then keeps its result", async () => {
    let answer!: (result: GoalCheckResult) => void;
    const check = vi
      .spyOn(client, "recheckMainQuest")
      .mockReturnValue(new Promise((resolve) => (answer = resolve)));
    const { result } = render();

    act(() => void result.current.run("check", GOAL));
    expect(result.current.pending).toEqual({ goalId: "g1", action: "check" });
    expect(check).toHaveBeenCalledWith("run-1", "g1", { base_revision: 3 });

    await act(async () => answer({ outcome: "completed", counted: [], quote: "Da ist er.", game_state: state(4) }));
    expect(result.current.pending).toBeNull();
    expect(result.current.feedback).toMatchObject({ goalId: "g1", result: { outcome: "completed", counted: [], quote: "Da ist er." } });
  });

  it("drops a result once the game moved past it", async () => {
    vi.spyOn(client, "recheckMainQuest").mockResolvedValue({ outcome: "open", counted: [], quote: null, game_state: state(3) });
    const { result, rerender } = render();
    await act(() => result.current.run("check", GOAL));
    expect(result.current.feedback).not.toBeNull();

    rerender({ revision: 4 });

    expect(result.current.feedback).toBeNull();
  });

  it("asks before giving up and does nothing without a yes", async () => {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
    const abandon = vi.spyOn(client, "abandonGoal").mockResolvedValue(state(4));
    const { result } = render();

    await act(() => result.current.run("abandon", GOAL));
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining("Den Kurier finden"));
    expect(abandon).not.toHaveBeenCalled();

    confirm.mockReturnValue(true);
    await act(() => result.current.run("abandon", GOAL));
    expect(abandon).toHaveBeenCalledWith("run-1", "g1", { base_revision: 3 });
    expect(result.current.feedback).toBeNull();
  });

  it("takes the question before giving up from outside when given", async () => {
    const browser = vi.spyOn(window, "confirm");
    const confirmAbandon = vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true);
    const abandon = vi.spyOn(client, "abandonGoal").mockResolvedValue(state(4));
    const { result } = render(3, { confirmAbandon });

    await act(() => result.current.run("abandon", GOAL));
    expect(abandon).not.toHaveBeenCalled();
    await act(() => result.current.run("abandon", GOAL));

    expect(confirmAbandon).toHaveBeenCalledWith(GOAL);
    expect(browser).not.toHaveBeenCalled();
    expect(abandon).toHaveBeenCalledTimes(1);
  });

  it("reopens without asking and keeps a refusal", async () => {
    const confirm = vi.spyOn(window, "confirm");
    vi.spyOn(client, "reopenGoal").mockRejectedValue(
      new ApiError(409, { error: "main_quest_already_open", detail: "offen" }),
    );
    const { result } = render();

    await act(() => result.current.run("reopen", GOAL));

    expect(confirm).not.toHaveBeenCalled();
    expect(result.current.feedback).toMatchObject({ goalId: "g1", error: { code: "main_quest_already_open" } });
  });

  it.each([
    ["story_model_unavailable", 502, false],
    // The reload after a conflict moves the revision by itself; the reason must stay readable.
    ["revision_conflict", 409, true],
  ])("refusal %s (HTTP %i) is still shown at the next revision: %s", async (code, status, kept) => {
    vi.spyOn(client, "recheckMainQuest").mockRejectedValue(new ApiError(status, { error: code, detail: "nein" }));
    const { result, rerender } = render();
    await act(() => result.current.run("check", GOAL));
    expect(result.current.feedback).toMatchObject({ error: { code } });

    rerender({ revision: 4 });

    expect(result.current.feedback !== null).toBe(kept);
  });
});
