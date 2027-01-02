import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  useAbandonGoalMutation,
  useChangeGoalStagesMutation,
  useRecheckMainQuestMutation,
  useRemoveGoalEntryMutation,
  useReopenGoalMutation,
} from "../../api/apiSlice";
import type { Goal, GoalCheckResult, GoalStageEdit } from "../../api/types";
import type { GoalAction } from "./goalModel";

/** What the last action left below its goal: what a check found, or a refusal. */
export interface GoalFeedback {
  goalId: string;
  result?: Pick<GoalCheckResult, "outcome" | "quote" | "counted">;
  error?: unknown;
}

export interface GoalActionsState {
  /** The action that is running; only one runs at a time. */
  pending: { goalId: string; action: GoalAction | "stages" | "remove" } | null;
  feedback: GoalFeedback | null;
  run: (action: GoalAction, goal: Goal) => Promise<void>;
  /** Whether it was saved; a refusal is left below the goal. */
  saveStages: (goal: Goal, stages: GoalStageEdit[]) => Promise<boolean>;
  removeEntry: (goal: Goal, stage: number, entry: number) => Promise<void>;
}

/** Check, give up, reopen and change a goal of the run at `revision`. What the last
 *  action left goes once the game moves past the state it belongs to.
 *  `confirmAbandon` answers whether a goal may be given up; without it the
 *  browser asks. */
export function useGoalActions({
  runId,
  revision,
  confirmAbandon,
}: {
  runId: string;
  revision: number;
  confirmAbandon?: (goal: Goal) => boolean;
}): GoalActionsState {
  const { t } = useTranslation();
  const [abandon] = useAbandonGoalMutation();
  const [reopen] = useReopenGoalMutation();
  const [check] = useRecheckMainQuestMutation();
  const [change] = useChangeGoalStagesMutation();
  const [remove] = useRemoveGoalEntryMutation();
  const [pending, setPending] = useState<GoalActionsState["pending"]>(null);
  const [last, setLast] = useState<(GoalFeedback & { revision?: number }) | null>(null);

  // A conflict reloads the game, which moves the revision; its reason stays.
  const refusal = (goalId: string, error?: { code?: string }) => ({
    goalId,
    error,
    ...(error?.code !== "revision_conflict" && { revision }),
  });

  const ask =
    confirmAbandon ?? ((goal: Goal) => window.confirm(t("play.goals.confirmAbandon", { title: goal.title })));

  async function run(action: GoalAction, goal: Goal) {
    if (action === "abandon" && !ask(goal)) {
      return;
    }
    const goalId = goal.id;
    const args = { runId, goalId, baseRevision: revision };
    setLast(null);
    setPending({ goalId, action });
    if (action === "check") {
      const response = await check(args);
      if ("data" in response && response.data) {
        const { outcome, quote, counted, game_state } = response.data;
        setLast({ goalId, result: { outcome, quote, counted }, revision: game_state.revision });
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

  async function changeGoal(
    goalId: string,
    action: "stages" | "remove",
    send: () => Promise<{ error?: unknown }>,
  ): Promise<boolean> {
    setLast(null);
    setPending({ goalId, action });
    const response = await send();
    if (response.error) {
      setLast(refusal(goalId, response.error as { code?: string }));
    }
    setPending(null);
    return !response.error;
  }

  const saveStages = (goal: Goal, stages: GoalStageEdit[]) =>
    changeGoal(goal.id, "stages", () => change({ runId, goalId: goal.id, baseRevision: revision, stages }));

  const removeEntry = async (goal: Goal, stage: number, entry: number) => {
    await changeGoal(goal.id, "remove", () =>
      remove({ runId, goalId: goal.id, baseRevision: revision, stage, entry }),
    );
  };

  const outdated = last?.revision !== undefined && revision > last.revision;
  return { pending, feedback: outdated ? null : last, run, saveStages, removeEntry };
}
