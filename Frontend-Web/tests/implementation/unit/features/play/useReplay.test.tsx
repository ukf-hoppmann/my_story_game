import { configureStore } from "@reduxjs/toolkit";
import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { Provider } from "react-redux";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import { ApiError } from "../../../../../src/api/client";
import * as client from "../../../../../src/api/client";
import { useReplay } from "../../../../../src/features/play/useReplay";

const calls = { refetch: vi.fn(), follow: vi.fn(), onStart: vi.fn(), onDone: vi.fn() };

function start() {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefault) => getDefault().concat(apiSlice.middleware),
  });
  const wrapper = ({ children }: { children: ReactNode }) => <Provider store={store}>{children}</Provider>;
  return renderHook(() => useReplay({ runId: "r", ...calls }), { wrapper });
}

describe("useReplay", () => {
  beforeEach(() => {
    vi.spyOn(client, "replayInput").mockResolvedValue({ input_id: "in-9", status: "pending" });
  });
  afterEach(() => {
    vi.restoreAllMocks();
    Object.values(calls).forEach((call) => call.mockReset());
  });

  it("remembers the input to retell and hands its text to the field", () => {
    const { result } = start();
    act(() => result.current.start("in-1", "Hallo.", 2));
    expect(result.current.target).toEqual({ inputId: "in-1", text: "Hallo.", laterTurns: 2 });
    expect(calls.onStart).toHaveBeenCalledWith("Hallo.");
  });

  it("cancels", () => {
    const { result } = start();
    act(() => result.current.start("in-1", null, 0));
    act(() => result.current.cancel());
    expect(result.current.target).toBeNull();
    expect(calls.onStart).toHaveBeenCalledWith(null);
    expect(calls.onDone).toHaveBeenCalledTimes(1);
  });

  it("sends the retelling and follows the answered input", async () => {
    const { result } = start();
    act(() => result.current.start("in-1", "Hallo.", 0));
    await act(() => result.current.confirm("Neu."));
    expect(client.replayInput).toHaveBeenCalledWith("r", "in-1", { player_input: "Neu." });
    expect(calls.follow).toHaveBeenCalledWith("in-9", "Neu.");
    expect(calls.onDone).toHaveBeenCalledTimes(1);
    expect(result.current.target).toBeNull();
  });

  it("keeps the target and reloads the run when refused, until the next start", async () => {
    vi.mocked(client.replayInput).mockRejectedValue(new ApiError(409, { error: "revision_conflict", detail: "x" }));
    const { result } = start();
    act(() => result.current.start("in-1", null, 0));
    await act(() => result.current.confirm(null));
    expect(calls.refetch).toHaveBeenCalledTimes(1);
    expect(calls.follow).not.toHaveBeenCalled();
    expect(result.current.target).not.toBeNull();
    expect(result.current.error).toBeTruthy();

    act(() => result.current.start("in-2", null, 0));
    expect(result.current.error).toBeUndefined();
  });

  it("does nothing on confirm without a target", async () => {
    const { result } = start();
    await act(() => result.current.confirm("x"));
    expect(client.replayInput).not.toHaveBeenCalled();
  });
});
