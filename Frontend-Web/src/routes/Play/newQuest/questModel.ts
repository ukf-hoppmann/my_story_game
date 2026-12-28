/** Rules of starting a new main quest without React; the backend checks again. */
import type { Goal } from "../../../api/types";
import { openMainQuest } from "../World/worldModel";

/** The backend takes at most this many rejected titles. */
const REJECTED_MAX = 10;

/** The main quest the latest turn completed or failed, while no other one is
 *  open. Giving one up is the player's own doing and does not count. */
export function justEndedQuest(goals: Goal[], currentTurn: number): Goal | undefined {
  if (openMainQuest(goals)) {
    return undefined;
  }
  return goals
    .filter(
      (goal) =>
        goal.kind === "main" &&
        (goal.status === "completed" || goal.status === "failed") &&
        goal.ended_at === currentTurn,
    )
    .at(-1);
}

/** Why a new quest cannot be started now, as a translation key. */
export function startLock({
  turnRunning,
  trackingOff,
}: {
  turnRunning: boolean;
  trackingOff: boolean;
}): string | undefined {
  if (turnRunning) {
    return "play.newQuest.locked.turnRunning";
  }
  return trackingOff ? "play.newQuest.locked.trackingOff" : undefined;
}

/** The proposed titles so far with one more, the latest ones only. */
export function withTitle(titles: string[], title: string): string[] {
  return [...titles, title].slice(-REJECTED_MAX);
}
