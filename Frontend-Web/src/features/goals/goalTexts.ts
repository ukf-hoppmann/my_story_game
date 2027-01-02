import type { GoalCheckResult } from "../../api/types";
import type { GoalAction } from "./goalModel";

/** Translation keys of what a goal says, for both user interfaces. */
export const ACTION_LABEL_KEYS: Record<GoalAction, string> = {
  check: "play.goals.actions.check",
  abandon: "play.goals.actions.abandon",
  reopen: "play.goals.actions.reopen",
};

const RESULT_KEYS = {
  open: "play.goals.result.open",
  completed: "play.goals.result.completed",
  failed: "play.goals.result.failed",
};

export const GOAL_ERROR_KEYS: Record<string, string> = {
  goal_not_found: "play.goals.errors.notFound",
  turn_in_progress: "play.goals.errors.turnInProgress",
  revision_conflict: "play.goals.errors.revisionConflict",
  quests_disabled: "play.goals.errors.questsDisabled",
  goal_not_open: "play.goals.errors.notOpen",
  goal_not_ended: "play.goals.errors.notEnded",
  main_quest_already_open: "play.goals.errors.mainQuestOpen",
  world_tracking_disabled: "play.goals.errors.trackingOff",
  goal_nothing_to_check: "play.goals.errors.nothingToCheck",
  goal_stages_invalid: "play.goals.errors.stagesInvalid",
  goal_stages_complete: "play.goals.errors.stagesComplete",
  goal_entry_not_found: "play.goals.errors.entryNotFound",
  story_model_unavailable: "play.goals.errors.modelUnavailable",
};

/** The sentence below what a check found. */
export function checkSentence(outcome: GoalCheckResult["outcome"], counted: number): string {
  return outcome === "open" && counted === 0 ? "play.goals.result.nothingNew" : RESULT_KEYS[outcome];
}
