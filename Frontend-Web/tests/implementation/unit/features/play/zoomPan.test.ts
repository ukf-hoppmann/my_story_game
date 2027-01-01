import { describe, expect, it } from "vitest";
import { IDENTITY_VIEW, MAX_SCALE, clampView, panBy, toggleZoomAt, zoomAt } from "../../../../../src/features/play/zoomPan";

const BOX = { width: 400, height: 300 };

describe("zoomAt", () => {
  it("keeps the point under the cursor fixed", () => {
    const view = zoomAt(IDENTITY_VIEW, 2, { x: 100, y: 50 }, BOX);
    expect(view.scale).toBe(2);
    // The content point under (100, 50) was (100, 50); after zooming it is
    // still drawn at (100, 50): x + 2 * 100 = 100.
    expect(view.x + view.scale * 100).toBeCloseTo(100);
    expect(view.y + view.scale * 50).toBeCloseTo(50);
  });

  it("never zooms out beyond the fitted picture", () => {
    expect(zoomAt(IDENTITY_VIEW, 0.5, { x: 10, y: 10 }, BOX)).toEqual(IDENTITY_VIEW);
  });

  it("caps the scale at the maximum", () => {
    expect(zoomAt(IDENTITY_VIEW, 100, { x: 200, y: 150 }, BOX).scale).toBe(MAX_SCALE);
  });

  it("returns to the centred fit when zooming back out", () => {
    const zoomed = zoomAt(IDENTITY_VIEW, 4, { x: 390, y: 290 }, BOX);
    expect(zoomAt(zoomed, 0.01, { x: 390, y: 290 }, BOX)).toEqual(IDENTITY_VIEW);
  });
});

describe("clampView / panBy", () => {
  it("keeps the picture covering the whole frame", () => {
    const view = clampView({ scale: 2, x: 50, y: -999 }, BOX);
    expect(view).toEqual({ scale: 2, x: 0, y: -300 });
  });

  it("pans by the drag distance within the bounds", () => {
    const start = { scale: 2, x: -100, y: -100 };
    expect(panBy(start, 30, -20, BOX)).toEqual({ scale: 2, x: -70, y: -120 });
  });

  it("does not pan an unzoomed picture", () => {
    expect(panBy(IDENTITY_VIEW, 40, 40, BOX)).toEqual(IDENTITY_VIEW);
  });
});

describe("toggleZoomAt", () => {
  it("zooms in on a fitted picture and out again from a zoomed one", () => {
    const zoomedIn = toggleZoomAt(IDENTITY_VIEW, { x: 200, y: 150 }, BOX);
    expect(zoomedIn.scale).toBe(2.5);
    expect(toggleZoomAt(zoomedIn, { x: 200, y: 150 }, BOX)).toEqual(IDENTITY_VIEW);
  });
});
