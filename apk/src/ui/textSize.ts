// The chosen text size, shared by every place that offers it.
import { useSyncExternalStore } from "react";
import { readStored, writeStored } from "@web/utils/storedText";
import { TEXT_SIZE_KEY, TEXT_SIZE_PERCENT, readTextSize, type TextSize } from "@web/utils/textSize";

const listeners = new Set<() => void>();

function current(): TextSize {
  return readTextSize(readStored(TEXT_SIZE_KEY));
}

/** Puts the stored size on the page's root, so every `rem` follows. "Normal"
 *  sets nothing, so the system's font size stays in charge. */
export function applyTextSize(): void {
  const size = current();
  document.documentElement.style.fontSize = size === "normal" ? "" : `${TEXT_SIZE_PERCENT[size]}%`;
}

function choose(size: TextSize): void {
  writeStored(TEXT_SIZE_KEY, size);
  applyTextSize();
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => void listeners.delete(listener);
}

export function useTextSize(): [TextSize, (size: TextSize) => void] {
  return [useSyncExternalStore(subscribe, current), choose];
}
