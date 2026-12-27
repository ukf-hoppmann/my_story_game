import type { Goal } from "../../../api/types";

/** The goals that are over, the one that ended last first. Within one turn the
 *  later begun comes first, then the later stored. */
export function endedGoals(goals: Goal[]): Goal[] {
  return goals
    .filter((goal) => goal.status !== "open")
    .reverse()
    .sort((a, b) => (b.ended_at ?? 0) - (a.ended_at ?? 0) || (b.started_at ?? 0) - (a.started_at ?? 0));
}

/** A translation key with its parameters. */
export interface TextRef {
  key: string;
  params?: Record<string, number>;
}

/** From when to when a goal ran; a goal without `started_at` is from the opening. */
export function goalPeriod({ started_at, ended_at }: Goal): TextRef {
  if (ended_at === null) {
    return started_at === null
      ? { key: "play.goals.period.sinceOpening" }
      : { key: "play.goals.period.since", params: { turn: started_at } };
  }
  if (started_at === ended_at) {
    return { key: "play.goals.period.single", params: { turn: ended_at } };
  }
  return started_at === null
    ? { key: "play.goals.period.openingTo", params: { to: ended_at } }
    : { key: "play.goals.period.span", params: { from: started_at, to: ended_at } };
}

export type GoalAction = "check" | "abandon" | "reopen";

/** What in the game may lock an action. */
export interface GoalSituation {
  turnRunning: boolean;
  trackingOff: boolean;
  /** Whether the game has an open main quest. */
  mainQuestOpen: boolean;
}

export interface GoalActions {
  actions: { action: GoalAction; allowed: boolean }[];
  /** Translation key that says why something is locked. */
  hint?: string;
}

/** The actions of one goal; the backend checks the same rules again. */
export function goalActions(goal: Goal, { turnRunning, trackingOff, mainQuestOpen }: GoalSituation): GoalActions {
  const offered: GoalAction[] = goal.status === "open" ? ["check", "abandon"] : ["reopen"];
  const lock = (action: GoalAction) => {
    if (turnRunning) {
      return "play.goals.locked.turnRunning";
    }
    if (action === "check" && trackingOff) {
      return "play.goals.locked.trackingOff";
    }
    if (action === "reopen" && goal.kind === "main" && mainQuestOpen) {
      return "play.goals.locked.mainQuestOpen";
    }
    return undefined;
  };
  const hint = offered.map(lock).find(Boolean);
  return {
    actions: offered.map((action) => ({ action, allowed: !lock(action) })),
    ...(hint && { hint }),
  };
}
