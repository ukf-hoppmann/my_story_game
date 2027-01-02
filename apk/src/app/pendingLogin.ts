import { readStored, writeStored } from "@web/utils/storedText";

const KEY = "storygame.pendingLogin";
const VALID_FOR_MS = 10 * 60_000;

/** The running login's verifier. It is kept on the device because Android may
 *  end the app while the browser window is open; it is worthless without the
 *  one-time code and never the session. */
export interface PendingLogin {
  start(verifier: string): void;
  /** null: no login is running. */
  verifier(): string | null;
  clear(): void;
}

export function createPendingLogin(now: () => number): PendingLogin {
  return {
    start: (verifier) => writeStored(KEY, JSON.stringify({ verifier, startedAt: now() })),
    verifier: () => {
      try {
        const { verifier, startedAt } = JSON.parse(readStored(KEY) ?? "") as Record<string, unknown>;
        if (typeof verifier !== "string" || typeof startedAt !== "number") return null;
        return now() - startedAt <= VALID_FOR_MS ? verifier : null;
      } catch {
        return null;
      }
    },
    clear: () => writeStored(KEY, ""),
  };
}
