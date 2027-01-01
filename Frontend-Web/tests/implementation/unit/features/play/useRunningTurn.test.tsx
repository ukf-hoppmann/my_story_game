import { configureStore } from "@reduxjs/toolkit";
import { act, renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { Provider } from "react-redux";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import { ApiError } from "../../../../../src/api/client";
import * as client from "../../../../../src/api/client";
import type { PlayerInput, PlayerInputSummary, StoryTurn } from "../../../../../src/api/types";
import { useRunningTurn } from "../../../../../src/features/play/useRunningTurn";

const TIME = "2026-09-10T00:00:00Z";

function input(status: "pending" | "failed" | "done", id = "in-1"): PlayerInput {
  return {
    input_id: id,
    text: "Hallo.",
    status,
    error: status === "failed" ? { kind: "model_failure", message: "Nein.", timeout_seconds: null } : null,
    created_at: TIME,
    result:
      status === "done"
        ? {
            state: { story: { current_turn_sequence: 4 } },
            continuation: { narration: "n", options: [] },
            proposed_change_count: 0,
            summary_failed: false,
            summary_failure_message: null,
          }
        : null,
  } as unknown as PlayerInput;
}

const refetch = vi.fn();
const onFinished = vi.fn();

function start(openInput: PlayerInputSummary | null = null, turns: StoryTurn[] = []) {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefault) => getDefault().concat(apiSlice.middleware),
  });
  const wrapper = ({ children }: { children: ReactNode }) => <Provider store={store}>{children}</Provider>;
  return renderHook(
    (props: { turns: StoryTurn[] }) =>
      useRunningTurn({ runId: "r", openInput, turns: props.turns, refetch, onFinished }),
    { wrapper, initialProps: { turns } },
  );
}

describe("useRunningTurn", () => {
  beforeEach(() => {
    vi.spyOn(client, "submitTurn").mockResolvedValue({ input_id: "in-1", status: "pending" });
    vi.spyOn(client, "fetchPlayerInput").mockResolvedValue(input("pending"));
  });
  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
    refetch.mockReset();
    onFinished.mockReset();
  });

  it("has nothing open without an input", () => {
    const { result } = start();
    expect(result.current.openPrompt).toBeNull();
    expect(result.current.turnRunning).toBe(false);
    expect(client.fetchPlayerInput).not.toHaveBeenCalled();
  });

  it("shows a submitted prompt as running and follows it", async () => {
    const { result } = start();
    await act(async () => {
      expect(await result.current.submit("Hallo.")).toBe(true);
    });
    expect(client.submitTurn).toHaveBeenCalledWith("r", { player_input: "Hallo." });
    expect(result.current.openPrompt).toEqual({ text: "Hallo.", status: "pending", error: null });
    expect(result.current.turnRunning).toBe(true);
    await waitFor(() => expect(client.fetchPlayerInput).toHaveBeenCalledWith("r", "in-1"));
  });

  it("reports a refused submission", async () => {
    vi.mocked(client.submitTurn).mockRejectedValue(new ApiError(409, { error: "turn_in_progress", detail: "x" }));
    const { result } = start();
    await act(async () => {
      expect(await result.current.submit("Hallo.")).toBe(false);
    });
    expect(result.current.openPrompt).toBeNull();
    expect(result.current.submitError).toBeTruthy();
  });

  it("reports a finished turn exactly once and stops asking", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.mocked(client.fetchPlayerInput).mockResolvedValueOnce(input("pending")).mockResolvedValue(input("done"));
    const { result, rerender } = start(input("pending"));
    expect(result.current.turnRunning).toBe(true);

    await act(() => vi.advanceTimersByTimeAsync(2100));
    await waitFor(() => expect(onFinished).toHaveBeenCalledWith(4));
    const asked = vi.mocked(client.fetchPlayerInput).mock.calls.length;
    await act(() => vi.advanceTimersByTimeAsync(10_000));
    rerender({ turns: [] });

    expect(refetch).toHaveBeenCalledTimes(1);
    expect(onFinished).toHaveBeenCalledTimes(1);
    expect(client.fetchPlayerInput).toHaveBeenCalledTimes(asked);
  });

  it("counts a done input as running until the run holds its turn", async () => {
    vi.mocked(client.fetchPlayerInput).mockResolvedValue(input("done"));
    const { result, rerender } = start(input("pending"));
    await waitFor(() => expect(onFinished).toHaveBeenCalled());
    expect(result.current.turnRunning).toBe(true);

    rerender({ turns: [{ input_id: "in-1" } as StoryTurn] });
    expect(result.current.openPrompt).toBeNull();
  });

  it("stops asking about a failed turn and offers it as failed", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.mocked(client.fetchPlayerInput).mockResolvedValue(input("failed"));
    const { result } = start(input("pending"));

    await waitFor(() => expect(result.current.failedInput).toEqual({ inputId: "in-1", text: "Hallo." }));
    await act(() => vi.advanceTimersByTimeAsync(10_000));

    expect(result.current.turnRunning).toBe(false);
    expect(client.fetchPlayerInput).toHaveBeenCalledTimes(1);
    expect(refetch).not.toHaveBeenCalled();
  });

  it("does not ask about a run's failed open input", () => {
    const { result } = start(input("failed"));
    expect(result.current.openPrompt?.status).toBe("failed");
    expect(client.fetchPlayerInput).not.toHaveBeenCalled();
  });

  it("follows an input handed to it and reports that one anew", async () => {
    vi.mocked(client.fetchPlayerInput).mockImplementation(async (_run, id) => input("done", id));
    const { result } = start(input("pending"));
    await waitFor(() => expect(onFinished).toHaveBeenCalledTimes(1));

    act(() => result.current.follow("in-9", null));

    await waitFor(() => expect(onFinished).toHaveBeenCalledTimes(2));
  });
});
