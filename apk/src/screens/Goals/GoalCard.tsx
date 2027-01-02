// One goal. The open quest stands open; an ended one shows its title and period
// and opens on a tap.
import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import type { Goal } from "@web/api/types";
import { GoalStatusPill } from "@web/components/GoalStatusPill/GoalStatusPill";
import { goalActions, goalPeriod, type GoalSituation } from "@web/features/goals/goalModel";
import { ACTION_LABEL_KEYS } from "@web/features/goals/goalTexts";
import type { GoalActionsState } from "@web/features/goals/useGoalActions";
import { ChevronDownIcon } from "@web/icons";
import { GoalFeedback } from "./GoalFeedback";
import { StageEditor } from "./StageEditor";
import { StageList } from "./StageList";

export interface GoalCardProps {
  goal: Goal;
  situation: GoalSituation;
  /** The id of the text that says why something is locked. */
  hintId: string;
  actions: GoalActionsState;
  /** Asks „wirklich aufgeben?“. */
  onAbandon: (goal: Goal) => void;
}

export function OpenGoal(props: GoalCardProps) {
  const { goal } = props;
  const { t } = useTranslation();
  const period = goalPeriod(goal);
  return (
    <section className="goal-card" aria-label={goal.title}>
      <div>
        <h3>{goal.title}</h3>
        <p className="goal-description">{goal.description}</p>
      </div>
      <div className="goal-meta">
        <GoalStatusPill status={goal.status} />
        <span>{t(period.key, period.params)}</span>
      </div>
      <GoalBody {...props} />
    </section>
  );
}

export function EndedGoal(props: GoalCardProps) {
  const { goal, actions } = props;
  const { t } = useTranslation();
  const id = useId();
  const [chosen, setChosen] = useState(false);
  // What a check just found has to be seen.
  const open = chosen || actions.feedback?.goalId === goal.id;
  const period = goalPeriod(goal);
  return (
    <li className="goal-card">
      <button type="button" className="goal-summary" aria-expanded={open} aria-controls={id} onClick={() => setChosen(!open)}>
        <span className="goal-summary-text">
          <span className="goal-summary-title">{goal.title}</span>
          <span>{t(period.key, period.params)}</span>
        </span>
        <GoalStatusPill status={goal.status} />
        <ChevronDownIcon className={open ? "goal-chevron goal-chevron--open" : "goal-chevron"} aria-hidden="true" />
      </button>
      {open && (
        <div id={id} className="goal-details">
          <p className="goal-description">{goal.description}</p>
          <GoalBody {...props} />
        </div>
      )}
    </li>
  );
}

function GoalBody({ goal, situation, hintId, actions, onAbandon }: GoalCardProps) {
  const { t } = useTranslation();
  const [editing, setEditing] = useState(false);
  const { pending, run } = actions;
  const open = goal.status === "open";
  const locked = situation.turnRunning || pending !== null;
  const lockedBy = situation.turnRunning ? hintId : undefined;
  const offered = goalActions(goal, situation).actions;

  function button({ action, allowed }: (typeof offered)[number]) {
    const checking = action === "check" && pending?.goalId === goal.id && pending.action === action;
    return (
      <button
        key={action}
        type="button"
        className={action === "abandon" ? "goal-button" : "goal-button goal-button--gold"}
        disabled={!allowed || pending !== null}
        aria-describedby={allowed ? undefined : hintId}
        onClick={() => (action === "abandon" ? onAbandon(goal) : void run(action, goal))}
      >
        {t(checking ? "play.goals.actions.checking" : ACTION_LABEL_KEYS[action])}
      </button>
    );
  }

  return (
    <>
      <StageList goal={goal} locked={locked} lockedBy={lockedBy} onRemove={actions.removeEntry} />
      {offered.filter(({ action }) => action !== "abandon").map(button)}
      {open && (
        <div className="goal-actions">
          {!editing && (
            <button type="button" className="goal-button" disabled={locked} aria-describedby={lockedBy} onClick={() => setEditing(true)}>
              {t("play.goals.stages.change")}
            </button>
          )}
          {offered.filter(({ action }) => action === "abandon").map(button)}
        </div>
      )}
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
      {actions.feedback?.goalId === goal.id && <GoalFeedback feedback={actions.feedback} />}
    </>
  );
}
