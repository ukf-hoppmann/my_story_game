// The stages of one goal with their progress; a stage with counted entries
// opens them, and an open quest can take one back.
import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import type { Goal, GoalStage } from "@web/api/types";
import { showsCounting } from "@web/components/GoalStages/stages";
import type { GoalActionsState } from "@web/features/goals/useGoalActions";
import { ChevronDownIcon } from "@web/icons";

export interface StageListProps {
  goal: Goal;
  locked: boolean;
  /** The id of the text that says why. */
  lockedBy: string | undefined;
  onRemove: GoalActionsState["removeEntry"];
}

export function StageList(props: StageListProps) {
  const { goal } = props;
  if (!showsCounting(goal.stages)) return null;
  return (
    <ul className="goal-stages">
      {goal.stages.map((stage, index) => (
        <Stage key={index} stage={stage} index={index} {...props} />
      ))}
    </ul>
  );
}

function Stage({ goal, stage, index, locked, lockedBy, onRemove }: StageListProps & { stage: GoalStage; index: number }) {
  const { t } = useTranslation();
  const id = useId();
  const [open, setOpen] = useState(false);
  const count = stage.entries.length;
  const head = (
    <>
      <span className="goal-stage-head">
        <span>{stage.text}</span>
        <span className="goal-stage-count">{t("play.goals.stages.progress", { count, target: stage.target })}</span>
        {count > 0 && <ChevronDownIcon className={open ? "goal-chevron goal-chevron--open" : "goal-chevron"} aria-hidden="true" />}
      </span>
      <span className="goal-bar" aria-hidden="true">
        <span style={{ width: `${Math.min(100, (count / stage.target) * 100)}%` }} />
      </span>
    </>
  );

  return (
    <li>
      {count > 0 ? (
        <button type="button" className="goal-stage" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
          {head}
        </button>
      ) : (
        <div className="goal-stage">{head}</div>
      )}
      {open && count > 0 && (
        <ul className="goal-entries" id={id}>
          {stage.entries.map((entry, entryIndex) => (
            <li key={entryIndex}>
              <span>{t("play.goals.stages.entry", { name: entry.name, turn: entry.counted_at })}</span>
              {goal.status === "open" && (
                <button
                  type="button"
                  className="goal-button goal-button--small"
                  disabled={locked}
                  aria-describedby={lockedBy}
                  aria-label={t("play.goals.stages.notCountedLabel", { name: entry.name })}
                  onClick={() => void onRemove(goal, index, entryIndex)}
                >
                  {t("play.goals.stages.notCounted")}
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}
