import { useId } from "react";
import { useTranslation } from "react-i18next";
import type { Goal } from "../../../api/types";
import { Button } from "../../../components/Button/Button";
import { ErrorBanner } from "../../../components/ErrorBanner/ErrorBanner";
import { GoalStatusPill } from "../../../components/GoalStatusPill/GoalStatusPill";
import { openMainQuest } from "../World/worldModel";
import { endedGoals, goalActions, goalPeriod, type GoalAction, type GoalSituation } from "./goalModel";
import type { GoalActionsState, GoalFeedback } from "./useGoalActions";
import "./GoalsView.css";

const ACTION_LABEL_KEYS: Record<GoalAction, string> = {
  check: "play.goals.actions.check",
  abandon: "play.goals.actions.abandon",
  reopen: "play.goals.actions.reopen",
};

const RESULT_KEYS = {
  open: "play.goals.result.open",
  completed: "play.goals.result.completed",
  failed: "play.goals.result.failed",
};

const ERROR_KEYS: Record<string, string> = {
  goal_not_found: "play.goals.errors.notFound",
  turn_in_progress: "play.goals.errors.turnInProgress",
  revision_conflict: "play.goals.errors.revisionConflict",
  quests_disabled: "play.goals.errors.questsDisabled",
  goal_not_open: "play.goals.errors.notOpen",
  goal_not_ended: "play.goals.errors.notEnded",
  main_quest_already_open: "play.goals.errors.mainQuestOpen",
  world_tracking_disabled: "play.goals.errors.trackingOff",
  goal_nothing_to_check: "play.goals.errors.nothingToCheck",
  story_model_unavailable: "play.goals.errors.modelUnavailable",
};

export interface GoalsViewProps {
  goals: Goal[];
  trackingOff: boolean;
  turnRunning: boolean;
  actions: GoalActionsState;
}

/** The page „Ziele“: the open main quest on top, the ended goals below. */
export function GoalsView({ goals, trackingOff, turnRunning, actions }: GoalsViewProps) {
  const { t } = useTranslation();
  const id = useId();
  const quest = openMainQuest(goals);
  const ended = endedGoals(goals);
  const situation: GoalSituation = { turnRunning, trackingOff, mainQuestOpen: quest !== undefined };

  // Why something is locked is said once: on top for a running turn, else per section.
  const turnHint = turnRunning ? `${id}-turn` : undefined;
  const hintOf = (list: Goal[]) =>
    turnRunning ? undefined : list.map((goal) => goalActions(goal, situation).hint).find(Boolean);
  const questHint = hintOf(quest ? [quest] : []);
  const endedHint = hintOf(ended);

  const entry = (goal: Goal, hintId: string) => (
    <GoalEntry goal={goal} situation={situation} hintId={turnHint ?? hintId} actions={actions} />
  );
  const orphaned = actions.feedback && !goals.some((goal) => goal.id === actions.feedback?.goalId);

  return (
    <div className="goals-view">
      <h1>{t("play.nav.goals")}</h1>

      {turnRunning && (
        <p id={turnHint} className="goals-note">
          {t("play.goals.locked.turnRunning")}
        </p>
      )}
      {orphaned && <Refusal error={actions.feedback?.error} />}

      <section aria-labelledby={`${id}-quest`}>
        <h2 id={`${id}-quest`}>{t("wizard.mainQuest.heading")}</h2>
        {quest ? (
          <div className="goals-card">
            {entry(quest, `${id}-quest-hint`)}
            {questHint && (
              <p id={`${id}-quest-hint`} className="goals-hint">
                {t(questHint)}
              </p>
            )}
          </div>
        ) : (
          <p className="goals-note">{t(trackingOff ? "play.goals.nextTrackingOff" : "play.goals.next")}</p>
        )}
      </section>

      {ended.length > 0 && (
        <section aria-labelledby={`${id}-ended`}>
          <h2 id={`${id}-ended`}>{t("play.goals.ended")}</h2>
          {endedHint && (
            <p id={`${id}-ended-hint`} className="goals-hint">
              {t(endedHint)}
            </p>
          )}
          <ul>
            {ended.map((goal) => (
              <li key={goal.id} className="goals-card">
                {entry(goal, `${id}-ended-hint`)}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function GoalEntry({
  goal,
  situation,
  hintId,
  actions,
}: {
  goal: Goal;
  situation: GoalSituation;
  hintId: string;
  actions: GoalActionsState;
}) {
  const { t } = useTranslation();
  const period = goalPeriod(goal);
  const { pending, run } = actions;
  const feedback = actions.feedback?.goalId === goal.id ? actions.feedback : null;

  return (
    <>
      <h3>{goal.title}</h3>
      <p className="goals-description">{goal.description}</p>
      <div className="goals-meta">
        <GoalStatusPill status={goal.status} />
        <span>{t(period.key, period.params)}</span>
      </div>
      <div className="goals-actions">
        {goalActions(goal, situation).actions.map(({ action, allowed }) => {
          const running = pending?.goalId === goal.id && pending.action === action;
          return (
            <Button
              key={action}
              variant={action === "check" ? "primary" : "ghost"}
              disabled={!allowed || pending !== null}
              aria-describedby={allowed ? undefined : hintId}
              onClick={() => void run(action, goal)}
            >
              {t(running && action === "check" ? "play.goals.actions.checking" : ACTION_LABEL_KEYS[action])}
            </Button>
          );
        })}
      </div>
      {feedback?.result && <CheckResult result={feedback.result} />}
      {Boolean(feedback?.error) && <Refusal error={feedback?.error} />}
    </>
  );
}

function CheckResult({ result }: { result: NonNullable<GoalFeedback["result"]> }) {
  const { t } = useTranslation();
  return (
    <div className="goals-result" role="status">
      <p>{t(RESULT_KEYS[result.outcome])}</p>
      {result.quote && <blockquote>{t("play.goals.result.quote", { quote: result.quote })}</blockquote>}
    </div>
  );
}

function Refusal({ error }: { error: unknown }) {
  return (
    <div className="goals-error" role="alert">
      <ErrorBanner error={error} knownCodes={ERROR_KEYS} fallbackKey="play.goals.errors.generic" />
    </div>
  );
}
