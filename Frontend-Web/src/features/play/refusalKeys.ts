/** Recovery copy for the refusals of "Ab hier neu erzählen" (`ErrorBanner`'s `knownCodes`). */
export const REPLAY_ERROR_KEYS: Record<string, string> = {
  not_a_run_member: "play.replay.errors.notAMember",
  input_not_found: "play.replay.errors.inputNotFound",
  run_not_active: "play.errors.runNotActive",
  rewind_multiplayer: "play.replay.errors.multiplayer",
  turn_in_progress: "play.errors.turnInProgress",
  revision_conflict: "play.errors.revisionConflict",
};

/** Recovery copy for the refusals of a turn: a stale run or a concurrent-edit
 *  conflict both need a reload, not just "something went wrong". */
export const TURN_ERROR_KEYS: Record<string, string> = {
  run_not_active: "play.errors.runNotActive",
  turn_in_progress: "play.errors.turnInProgress",
  revision_conflict: "play.errors.revisionConflict",
};
