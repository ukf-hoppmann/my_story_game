/** The view of a zoomed picture: the whole picture is drawn at `scale`, and
 *  `x`/`y` move its top-left corner inside the frame (both zero or negative,
 *  so the picture always covers the frame). All functions are pure. */
export interface View {
  scale: number;
  x: number;
  y: number;
}

export interface Box {
  width: number;
  height: number;
}

export interface Point {
  x: number;
  y: number;
}

export const MIN_SCALE = 1;
export const MAX_SCALE = 8;
/** The scale a double click zooms to. */
export const DOUBLE_CLICK_SCALE = 2.5;
/** The factor of one click on the zoom buttons or one `+`/`-` key press. */
export const STEP_FACTOR = 1.5;

export const IDENTITY_VIEW: View = { scale: MIN_SCALE, x: 0, y: 0 };

/** Limits the scale and keeps the picture covering the frame. An unzoomed
 *  picture always sits at its fitted position. */
export function clampView(view: View, box: Box): View {
  const scale = Math.min(MAX_SCALE, Math.max(MIN_SCALE, view.scale));
  if (scale === MIN_SCALE) {
    return IDENTITY_VIEW;
  }
  return {
    scale,
    x: Math.min(0, Math.max(box.width - box.width * scale, view.x)),
    y: Math.min(0, Math.max(box.height - box.height * scale, view.y)),
  };
}

/** Multiplies the scale by `factor`, keeping the picture point under `point`
 *  (frame coordinates) where it is. */
export function zoomAt(view: View, factor: number, point: Point, box: Box): View {
  const scale = Math.min(MAX_SCALE, Math.max(MIN_SCALE, view.scale * factor));
  const ratio = scale / view.scale;
  return clampView(
    {
      scale,
      x: point.x - (point.x - view.x) * ratio,
      y: point.y - (point.y - view.y) * ratio,
    },
    box,
  );
}

/** Moves the picture by the drag distance, within the frame. */
export function panBy(view: View, dx: number, dy: number, box: Box): View {
  return clampView({ ...view, x: view.x + dx, y: view.y + dy }, box);
}

/** Double click: from the fitted picture zoom in on `point`, otherwise back to the fit. */
export function toggleZoomAt(view: View, point: Point, box: Box): View {
  if (view.scale > MIN_SCALE) {
    return IDENTITY_VIEW;
  }
  return zoomAt(view, DOUBLE_CLICK_SCALE, point, box);
}
