import { fireEvent, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useLightboxKeys } from "../../../../../src/routes/Play/useLightboxKeys";

function press(key: string) {
  fireEvent.keyDown(document.body, { key });
}

describe("useLightboxKeys", () => {
  it("maps the keys to close, zoom and reset, and stops listening on unmount", () => {
    const actions = { onClose: vi.fn(), zoomIn: vi.fn(), zoomOut: vi.fn(), reset: vi.fn() };
    const { unmount } = renderHook(() => useLightboxKeys(actions));

    ["+", "=", "-", "0", "Escape", "a"].forEach(press);
    expect(actions.zoomIn).toHaveBeenCalledTimes(2);
    expect(actions.zoomOut).toHaveBeenCalledTimes(1);
    expect(actions.reset).toHaveBeenCalledTimes(1);
    expect(actions.onClose).toHaveBeenCalledTimes(1);

    unmount();
    press("Escape");
    expect(actions.onClose).toHaveBeenCalledTimes(1);
  });
});
