import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useAbandonGoalMutation, useRecheckMainQuestMutation, useReopenGoalMutation } from "../../../api/apiSlice";
import type { Goal, GoalCheckResult } from "../../../api/types";
import type { GoalAction } from "./goalModel";

/** What the last action left below its goal: what a check found, or a refusal. */
export interface GoalFeedback {
  goalId: string;
  result?: Pick<GoalCheckResult, "outcome" | "quote">;
  error?: unknown;
}

export interface GoalActionsState {
  /** The action that is running; only one runs at a time. */
  pending: { goalId: string; action: GoalAction } | null;
  feedback: GoalFeedback | null;
  run: (action: GoalAction, goal: Goal) => Promise<void>;
}

/** Check, give up and reopen a goal of the run at `revision`. What the last
 *  action left goes once the game moves past the state it belongs to. */
export function useGoalActions({ runId, revision }: { runId: string; revision: number }): GoalActionsState {
  const { t } = useTranslation();
  const [abandon] = useAbandonGoalMutation();
  const [reopen] = useReopenGoalMutation();
  const [check] = useRecheckMainQuestMutation();
  const [pending, setPending] = useState<GoalActionsState["pending"]>(null);
  const [last, setLast] = useState<(GoalFeedback & { revision?: number }) | null>(null);

  // A conflict reloads the game, which moves the revision; its reason stays.
  const refusal = (goalId: string, error?: { code?: string }) => ({
    goalId,
    error,
    ...(error?.code !== "revision_conflict" && { revision }),
  });

  async function run(action: GoalAction, goal: Goal) {
    if (action === "abandon" && !window.confirm(t("play.goals.confirmAbandon", { title: goal.title }))) {
      return;
    }
    const goalId = goal.id;
    const args = { runId, goalId, baseRevision: revision };
    setLast(null);
    setPending({ goalId, action });
    if (action === "check") {
      const response = await check(args);
      if ("data" in response && response.data) {
        const { outcome, quote, game_state } = response.data;
        setLast({ goalId, result: { outcome, quote }, revision: game_state.revision });
      } else {
        setLast(refusal(goalId, response.error));
      }
    } else {
      const response = await (action === "abandon" ? abandon : reopen)(args);
      if (response.error) {
        setLast(refusal(goalId, response.error));
      }
    }
    setPending(null);
  }

  const outdated = last?.revision !== undefined && revision > last.revision;
  return { pending, feedback: outdated ? null : last, run };
}
