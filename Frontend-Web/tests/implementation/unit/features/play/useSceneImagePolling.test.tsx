import { renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useSceneImagePolling } from "../../../../../src/features/play/useSceneImagePolling";

describe("useSceneImagePolling", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("refetches every 2 s only while an image is pending", () => {
    const refetch = vi.fn();
    const { rerender, unmount } = renderHook(({ pending }) => useSceneImagePolling(pending, refetch), {
      initialProps: { pending: false },
    });
    vi.advanceTimersByTime(4000);
    expect(refetch).not.toHaveBeenCalled();

    rerender({ pending: true });
    vi.advanceTimersByTime(4000);
    expect(refetch).toHaveBeenCalledTimes(2);

    rerender({ pending: false });
    vi.advanceTimersByTime(4000);
    expect(refetch).toHaveBeenCalledTimes(2);

    rerender({ pending: true });
    unmount();
    vi.advanceTimersByTime(4000);
    expect(refetch).toHaveBeenCalledTimes(2);
  });
});
