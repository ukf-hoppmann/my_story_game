// How much room the window has. It follows the window, not the device: a split
// screen or a foldable counts as what it shows.
import { useSyncExternalStore } from "react";
import { fullHeight, subscribeWindow } from "./useKeyboardOpen";

/** `compact`: the phone, the bar below. `rail`: the bar at the left, one column.
 *  `split`: the bar at the left, and a game's story beside the chosen page. */
export type Layout = "compact" | "rail" | "split";

const RAIL_PX = 600;
const SPLIT_PX = 840;
/** A lower window is a phone on its side: too low for two columns. */
const SPLIT_HEIGHT_PX = 480;

export function layoutFor(width: number, height: number): Layout {
  if (width < RAIL_PX) return "compact";
  return width >= SPLIT_PX && height >= SPLIT_HEIGHT_PX ? "split" : "rail";
}

/** The height counts without the keyboard, so typing never rearranges the page. */
export function useLayout(): Layout {
  return useSyncExternalStore(subscribeWindow, () => layoutFor(window.innerWidth, fullHeight()));
}
