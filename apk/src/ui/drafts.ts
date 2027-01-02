// Unsent texts per game. They belong to the signed-in account: app/store
// clears them with everything else of a user.
import { readStored, writeStored } from "@web/utils/storedText";

const KEY = "storygame.drafts";

function all(): Record<string, string> {
  try {
    const stored: unknown = JSON.parse(readStored(KEY) ?? "");
    return typeof stored === "object" && stored !== null ? (stored as Record<string, string>) : {};
  } catch {
    return {};
  }
}

export function readDraft(runId: string): string {
  const text = all()[runId];
  return typeof text === "string" ? text : "";
}

export function writeDraft(runId: string, text: string): void {
  const drafts = all();
  if (text) drafts[runId] = text;
  else delete drafts[runId];
  writeStored(KEY, JSON.stringify(drafts));
}

export function clearDrafts(): void {
  writeStored(KEY, "");
}
