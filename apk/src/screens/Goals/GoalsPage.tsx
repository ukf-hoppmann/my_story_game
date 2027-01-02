// The page „Ziele“: the open main quest on top, the ended goals below. What runs
// and what was proposed belongs to the session of the game, not to this page.
import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import type { Goal } from "@web/api/types";
import { NewMainQuest } from "@web/components/NewMainQuest/NewMainQuest";
import { endedGoals, goalActions, type GoalSituation } from "@web/features/goals/goalModel";
import { startLock } from "@web/features/goals/questModel";
import { openMainQuest } from "@web/features/world/worldModel";
import type { GamePageProps } from "../../ui/gamePage";
import { ConfirmSheet } from "../../ui/Sheet";
import { EndedGoal, OpenGoal, type GoalCardProps } from "./GoalCard";
import { Refusal } from "./GoalFeedback";
import "./Goals.css";

export function GoalsPage({ doc, session }: GamePageProps) {
  const { t } = useTranslation();
  const id = useId();
  const { trackingOff, turnRunning, goalActions: actions, newQuest } = session;
  const goals = doc.game_state.world.goals;
  const quest = openMainQuest(goals);
  const ended = endedGoals(goals);
  const situation: GoalSituation = { turnRunning, trackingOff, mainQuestOpen: quest !== undefined };
  const [abandoning, setAbandoning] = useState<string | null>(null);
  const toAbandon = goals.find((goal) => goal.id === abandoning && goal.status === "open");

  // Why something is locked is said once: on top for a running turn, else per section.
  const turnHint = turnRunning ? `${id}-turn` : undefined;
  const hintOf = (list: Goal[]) =>
    turnRunning ? undefined : list.map((goal) => goalActions(goal, situation).hint).find(Boolean);
  const questHint = hintOf(quest ? [quest] : []);
  const endedHint = hintOf(ended);
  const orphaned = actions.feedback && !goals.some((goal) => goal.id === actions.feedback?.goalId);

  const card = (goal: Goal, hintId: string): GoalCardProps => ({
    goal,
    situation,
    hintId: turnHint ?? hintId,
    actions,
    onAbandon: (chosen) => setAbandoning(chosen.id),
  });

  return (
    <div className="page goals-page">
      {turnRunning && (
        <p id={turnHint} className="goal-note">
          {t("play.goals.locked.turnRunning")}
        </p>
      )}
      {orphaned && <Refusal error={actions.feedback?.error} />}

      <h2 className="goal-heading">{t("wizard.mainQuest.heading")}</h2>
      {quest ? (
        <>
          <OpenGoal key={quest.id} {...card(quest, `${id}-quest-hint`)} />
          {questHint && (
            <p id={`${id}-quest-hint`} className="goal-note">
              {t(questHint)}
            </p>
          )}
        </>
      ) : (
        <>
          <p className="goal-note">{t("play.newQuest.none")}</p>
          <NewMainQuest controller={newQuest} lock={startLock({ turnRunning, trackingOff })} lockedBy={turnHint} />
        </>
      )}

      {ended.length > 0 && (
        <>
          <h2 className="goal-heading">{t("play.goals.ended")}</h2>
          {endedHint && (
            <p id={`${id}-ended-hint`} className="goal-note">
              {t(endedHint)}
            </p>
          )}
          <ul className="goal-list">
            {ended.map((goal) => (
              <EndedGoal key={goal.id} {...card(goal, `${id}-ended-hint`)} />
            ))}
          </ul>
        </>
      )}

      {toAbandon && (
        <ConfirmSheet
          title={t("app.goals.abandonTitle")}
          message={t("play.goals.confirmAbandon", { title: toAbandon.title })}
          confirmLabel={t("play.goals.actions.abandon")}
          onConfirm={() => void actions.run("abandon", toAbandon)}
          onClose={() => setAbandoning(null)}
        />
      )}
    </div>
  );
}
