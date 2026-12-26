import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useStoredChoice } from "../../../../src/utils/useStoredChoice";

const read = (stored: string | null) => (stored === "b" ? "b" : "a");

describe("useStoredChoice", () => {
  beforeEach(() => localStorage.clear());
  afterEach(() => vi.restoreAllMocks());

  it("starts with what is stored, or with what `read` makes of nothing", () => {
    expect(renderHook(() => useStoredChoice("k", read)).result.current[0]).toBe("a");
    localStorage.setItem("k", "b");
    expect(renderHook(() => useStoredChoice("k", read)).result.current[0]).toBe("b");
  });

  it("changes the value and stores it as text", () => {
    const { result } = renderHook(() => useStoredChoice("k", (stored) => stored === "true"));
    act(() => result.current[1](true));
    expect(result.current[0]).toBe(true);
    expect(localStorage.getItem("k")).toBe("true");
  });

  it("keeps the choice for this visit when the storage is blocked", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    const { result } = renderHook(() => useStoredChoice("k", read));
    expect(result.current[0]).toBe("a");
    act(() => result.current[1]("b"));
    expect(result.current[0]).toBe("b");
  });
});
