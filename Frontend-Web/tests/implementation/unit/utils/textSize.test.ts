import { afterEach, describe, expect, it, vi } from "vitest";
import appReducer, { textSizeChosen } from "../../../../src/app/appSlice";
import { TEXT_SIZE_KEY, TEXT_SIZE_PERCENT, readTextSize } from "../../../../src/utils/textSize";

describe("text size", () => {
  afterEach(() => {
    localStorage.clear();
    vi.resetModules();
  });

  it("reads a stored size and falls back to normal", () => {
    expect(readTextSize("large")).toBe("large");
    expect(readTextSize(null)).toBe("normal");
    expect(readTextSize("huge")).toBe("normal");
    expect(readTextSize("toString")).toBe("normal");
  });

  it("orders the four sizes around 100 percent", () => {
    expect(Object.values(TEXT_SIZE_PERCENT)).toEqual([87.5, 100, 115, 130]);
  });

  it("starts with the stored size and takes a new choice", () => {
    localStorage.setItem(TEXT_SIZE_KEY, "xlarge");
    const start = appReducer(undefined, { type: "init" });
    expect(start.textSize).toBe("xlarge");
    expect(appReducer(start, textSizeChosen("small")).textSize).toBe("small");
  });
});
