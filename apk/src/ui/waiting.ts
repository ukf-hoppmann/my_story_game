/** What to show while the backend has not answered yet. */
export type WaitingView = "offline" | "checking" | "starting" | "unreachable";

/** A sleeping backend takes up to about a minute to start. */
const SERVER_START_MS = 75_000;
const QUICK_ANSWER_MS = 3_000;

export function waitingView(online: boolean, waitedMs: number): WaitingView {
  if (!online) return "offline";
  if (waitedMs < QUICK_ANSWER_MS) return "checking";
  return waitedMs < SERVER_START_MS ? "starting" : "unreachable";
}
