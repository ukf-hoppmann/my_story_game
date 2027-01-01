import { useCallback, useEffect, useRef, useState } from "react";
import type { PointerEvent as ReactPointerEvent } from "react";
import {
  IDENTITY_VIEW,
  STEP_FACTOR,
  panBy,
  toggleZoomAt,
  zoomAt,
  type Box,
  type Point,
  type View,
} from "./zoomPan";

/** Pointer moves below this many pixels still count as a click. */
const DRAG_THRESHOLD_PX = 4;

/** Zoom and pan of a picture inside a frame: mouse wheel, pinch, drag, double
 *  click, and step functions for buttons and keys. Attach `frameRef` and
 *  `frameHandlers` to the frame and draw the picture with `view`. */
export function useZoomPan() {
  const frameRef = useRef<HTMLDivElement>(null);
  const [view, setView] = useState<View>(IDENTITY_VIEW);
  const viewRef = useRef(view);

  const pointers = useRef(new Map<number, Point>());
  const gesture = useRef<{ moved: boolean; pinchDistance?: number }>({ moved: false });
  const justDragged = useRef(false);

  const measure = useCallback((): { box: Box; origin: Point } => {
    const rect = frameRef.current?.getBoundingClientRect();
    return {
      box: { width: rect?.width ?? 0, height: rect?.height ?? 0 },
      origin: { x: rect?.left ?? 0, y: rect?.top ?? 0 },
    };
  }, []);

  const apply = useCallback((next: View) => {
    viewRef.current = next;
    setView(next);
  }, []);

  const zoomBy = useCallback(
    (factor: number, point?: Point) => {
      const { box } = measure();
      apply(zoomAt(viewRef.current, factor, point ?? { x: box.width / 2, y: box.height / 2 }, box));
    },
    [apply, measure],
  );

  const reset = useCallback(() => apply(IDENTITY_VIEW), [apply]);
  const zoomIn = useCallback(() => zoomBy(STEP_FACTOR), [zoomBy]);
  const zoomOut = useCallback(() => zoomBy(1 / STEP_FACTOR), [zoomBy]);

  // The wheel listener must be non-passive to stop the page from scrolling.
  useEffect(() => {
    const frame = frameRef.current;
    if (!frame) {
      return;
    }
    function handleWheel(event: WheelEvent) {
      event.preventDefault();
      const { origin } = measure();
      zoomBy(Math.exp(-event.deltaY * 0.0015), {
        x: event.clientX - origin.x,
        y: event.clientY - origin.y,
      });
    }
    frame.addEventListener("wheel", handleWheel, { passive: false });
    return () => frame.removeEventListener("wheel", handleWheel);
  }, [measure, zoomBy]);

  function distanceBetweenPointers(): number | undefined {
    const [first, second] = [...pointers.current.values()];
    return second ? Math.hypot(first.x - second.x, first.y - second.y) : undefined;
  }

  const frameHandlers = {
    onPointerDown(event: ReactPointerEvent<HTMLDivElement>) {
      event.currentTarget.setPointerCapture?.(event.pointerId);
      pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
      gesture.current = { moved: false, pinchDistance: distanceBetweenPointers() };
    },
    onPointerMove(event: ReactPointerEvent<HTMLDivElement>) {
      const previous = pointers.current.get(event.pointerId);
      if (!previous) {
        return;
      }
      const current = { x: event.clientX, y: event.clientY };
      pointers.current.set(event.pointerId, current);
      const { box, origin } = measure();
      const distance = distanceBetweenPointers();
      if (distance !== undefined && gesture.current.pinchDistance) {
        const [first, second] = [...pointers.current.values()];
        const centre = {
          x: (first.x + second.x) / 2 - origin.x,
          y: (first.y + second.y) / 2 - origin.y,
        };
        apply(zoomAt(viewRef.current, distance / gesture.current.pinchDistance, centre, box));
        gesture.current = { moved: true, pinchDistance: distance };
        return;
      }
      const dx = current.x - previous.x;
      const dy = current.y - previous.y;
      if (!gesture.current.moved && Math.hypot(dx, dy) < DRAG_THRESHOLD_PX) {
        return;
      }
      gesture.current.moved = true;
      apply(panBy(viewRef.current, dx, dy, box));
    },
    onPointerUp(event: ReactPointerEvent<HTMLDivElement>) {
      pointers.current.delete(event.pointerId);
      if (gesture.current.moved) {
        // The click that ends a drag must not close the lightbox.
        justDragged.current = true;
        setTimeout(() => {
          justDragged.current = false;
        }, 0);
      }
      gesture.current = { moved: false, pinchDistance: distanceBetweenPointers() };
    },
    onPointerCancel(event: ReactPointerEvent<HTMLDivElement>) {
      pointers.current.delete(event.pointerId);
      gesture.current = { moved: false };
    },
    onDoubleClick(event: React.MouseEvent<HTMLDivElement>) {
      const { box, origin } = measure();
      apply(toggleZoomAt(viewRef.current, { x: event.clientX - origin.x, y: event.clientY - origin.y }, box));
    },
  };

  return {
    view,
    frameRef,
    frameHandlers,
    zoomIn,
    zoomOut,
    reset,
    /** True right after a drag ended; a backdrop click then is no real click. */
    wasJustDragged: () => justDragged.current,
  };
}
