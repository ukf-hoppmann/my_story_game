import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import type { Goal } from "../../../api/types";
import { Button } from "../../../components/Button/Button";
import { ErrorBanner } from "../../../components/ErrorBanner/ErrorBanner";
import { GoalStatusPill } from "../../../components/GoalStatusPill/GoalStatusPill";
import { showsCounting } from "../../../components/GoalStages/stages";
import { openMainQuest } from "../../../features/world/worldModel";
import { NewMainQuest } from "../../../components/NewMainQuest/NewMainQuest";
import { startLock } from "../../../features/goals/questModel";
import type { NewMainQuestState } from "../../../features/goals/useNewMainQuest";
import { endedGoals, goalActions, goalPeriod, type GoalAction, type GoalSituation } from "../../../features/goals/goalModel";
import { StageEditor } from "./StageEditor";
import type { GoalActionsState, GoalFeedback } from "../../../features/goals/useGoalActions";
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
  goal_stages_invalid: "play.goals.errors.stagesInvalid",
  goal_stages_complete: "play.goals.errors.stagesComplete",
  goal_entry_not_found: "play.goals.errors.entryNotFound",
  story_model_unavailable: "play.goals.errors.modelUnavailable",
};

export interface GoalsViewProps {
  goals: Goal[];
  trackingOff: boolean;
  turnRunning: boolean;
  actions: GoalActionsState;
  newQuest: NewMainQuestState;
}

/** The page „Ziele“: the open main quest on top, the ended goals below. */
export function GoalsView({ goals, trackingOff, turnRunning, actions, newQuest }: GoalsViewProps) {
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
    <GoalEntry
      goal={goal}
      situation={situation}
      hintId={turnHint ?? hintId}
      actions={actions}
    />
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
          <>
            <p className="goals-note">{t("play.newQuest.none")}</p>
            <NewMainQuest
              controller={newQuest}
              lock={startLock({ turnRunning, trackingOff })}
              lockedBy={turnHint}
            />
          </>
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
  const [editing, setEditing] = useState(false);
  const open = goal.status === "open";
  const locked = situation.turnRunning || pending !== null;
  const lockedBy = situation.turnRunning ? hintId : undefined;

  return (
    <>
      <h3>{goal.title}</h3>
      <p className="goals-description">{goal.description}</p>
      <div className="goals-meta">
        <GoalStatusPill status={goal.status} />
        <span>{t(period.key, period.params)}</span>
      </div>
      <StageList goal={goal} locked={locked} lockedBy={lockedBy} onRemove={actions.removeEntry} />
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
        {open && !editing && (
          <Button variant="ghost" disabled={locked} aria-describedby={lockedBy} onClick={() => setEditing(true)}>
            {t("play.goals.stages.change")}
          </Button>
        )}
      </div>
      {open && editing && (
        <StageEditor
          // Stages changed elsewhere start a fresh draft; a counted entry does not.
          key={JSON.stringify(goal.stages.map(({ text, target }) => [text, target]))}
          goal={goal}
          disabled={locked}
          onSave={(stages) => actions.saveStages(goal, stages)}
          onClose={() => setEditing(false)}
        />
      )}
      {feedback?.result && <CheckResult result={feedback.result} />}
      {Boolean(feedback?.error) && <Refusal error={feedback?.error} />}
    </>
  );
}

/** The stages with what is counted; an open quest can take an entry back. */
function StageList({
  goal,
  locked,
  lockedBy,
  onRemove,
}: {
  goal: Goal;
  locked: boolean;
  lockedBy: string | undefined;
  onRemove: GoalActionsState["removeEntry"];
}) {
  const { t } = useTranslation();
  if (!showsCounting(goal.stages)) {
    return null;
  }
  return (
    <ul className="goals-stages">
      {goal.stages.map((stage, stageIndex) => (
        <li key={stageIndex}>
          <div className="goals-stage-head">
            <span>{stage.text}</span>
            <span className="goals-stage-count">
              {t("play.goals.stages.progress", { count: stage.entries.length, target: stage.target })}
            </span>
          </div>
          {stage.entries.length > 0 && (
            <ul className="goals-entries">
              {stage.entries.map((entry, entryIndex) => (
                <li key={entryIndex}>
                  <span>{t("play.goals.stages.entry", { name: entry.name, turn: entry.counted_at })}</span>
                  {goal.status === "open" && (
                    <button
                      type="button"
                      className="goals-entry-remove"
                      disabled={locked}
                      aria-describedby={lockedBy}
                      aria-label={t("play.goals.stages.notCountedLabel", { name: entry.name })}
                      onClick={() => void onRemove(goal, stageIndex, entryIndex)}
                    >
                      {t("play.goals.stages.notCounted")}
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ul>
  );
}

function CheckResult({ result }: { result: NonNullable<GoalFeedback["result"]> }) {
  const { t } = useTranslation();
  const { outcome, quote, counted } = result;
  const sentence =
    outcome === "open" && counted.length === 0 ? "play.goals.result.nothingNew" : RESULT_KEYS[outcome];
  return (
    <div className="goals-result" role="status">
      {counted.length > 0 && (
        <>
          <p>{t("play.goals.result.counted")}</p>
          <ul>
            {counted.map((item, index) => (
              <li key={index}>
                {t("play.goals.stages.entry", { name: item.name, turn: item.turn })}
                <blockquote>{t("play.goals.result.quote", { quote: item.quote })}</blockquote>
              </li>
            ))}
          </ul>
        </>
      )}
      <p>{t(sentence)}</p>
      {quote && !counted.some((item) => item.quote === quote) && (
        <blockquote>{t("play.goals.result.quote", { quote })}</blockquote>
      )}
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
