const SWIPE_PX = 60;

/** Which way a finished move pages through the versions: 1 to the older one
 *  (finger to the right), -1 to the newer one, 0 for anything else. */
export function swipeStep(dx: number, dy: number): -1 | 0 | 1 {
  if (Math.abs(dx) < SWIPE_PX || Math.abs(dx) < Math.abs(dy)) return 0;
  return dx > 0 ? 1 : -1;
}
