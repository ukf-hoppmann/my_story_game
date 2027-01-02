import { useSyncExternalStore } from "react";

/** A keyboard takes at least this much of the height. */
const KEYBOARD_PX = 150;

// The greatest height seen per width: a turned device starts anew.
const fullHeights = new Map<number, number>();

/** The window's height at this width as it is without a keyboard. */
export function fullHeight(): number {
  const { innerWidth: width, innerHeight } = window;
  const height = window.visualViewport?.height ?? innerHeight;
  const full = Math.max(fullHeights.get(width) ?? 0, innerHeight, height);
  fullHeights.set(width, full);
  return full;
}

function keyboardOpen(): boolean {
  const height = window.visualViewport?.height ?? window.innerHeight;
  const full = fullHeight();
  const focused = document.activeElement;
  const typing = focused instanceof HTMLTextAreaElement || focused instanceof HTMLInputElement;
  return typing && full - height > KEYBOARD_PX;
}

export function subscribeWindow(changed: () => void): () => void {
  const viewport = window.visualViewport;
  window.addEventListener("resize", changed);
  viewport?.addEventListener("resize", changed);
  document.addEventListener("focusin", changed);
  document.addEventListener("focusout", changed);
  return () => {
    window.removeEventListener("resize", changed);
    viewport?.removeEventListener("resize", changed);
    document.removeEventListener("focusin", changed);
    document.removeEventListener("focusout", changed);
  };
}

/** Whether the on-screen keyboard is taking up the screen. */
export function useKeyboardOpen(): boolean {
  return useSyncExternalStore(subscribeWindow, keyboardOpen);
}
