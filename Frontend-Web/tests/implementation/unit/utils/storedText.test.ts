import { afterEach, describe, expect, it, vi } from "vitest";
import { readStored, writeStored } from "../../../../src/utils/storedText";

describe("storedText", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it("reads back what was written and null without a value", () => {
    expect(readStored("k")).toBeNull();
    writeStored("k", "v");
    expect(readStored("k")).toBe("v");
  });

  it("stays quiet when the storage is blocked", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    expect(() => writeStored("k", "v")).not.toThrow();
    expect(readStored("k")).toBeNull();
  });
});
