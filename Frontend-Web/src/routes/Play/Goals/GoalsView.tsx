import { useId } from "react";
import { useTranslation } from "react-i18next";
import type { Goal } from "../../../api/types";
import { GoalStatusPill } from "../../../components/GoalStatusPill/GoalStatusPill";
import { openMainQuest } from "../World/worldModel";
import { endedGoals, goalPeriod } from "./goalModel";
import "./GoalsView.css";

/** The page „Ziele“: the open main quest on top, the ended goals below. */
export function GoalsView({ goals, trackingOff }: { goals: Goal[]; trackingOff: boolean }) {
  const { t } = useTranslation();
  const id = useId();
  const quest = openMainQuest(goals);
  const ended = endedGoals(goals);

  return (
    <div className="goals-view">
      <h1>{t("play.nav.goals")}</h1>

      <section aria-labelledby={`${id}-quest`}>
        <h2 id={`${id}-quest`}>{t("wizard.mainQuest.heading")}</h2>
        {quest ? (
          <div className="goals-card">
            <GoalEntry goal={quest} />
          </div>
        ) : (
          <p className="goals-note">{t(trackingOff ? "play.goals.nextTrackingOff" : "play.goals.next")}</p>
        )}
      </section>

      {ended.length > 0 && (
        <section aria-labelledby={`${id}-ended`}>
          <h2 id={`${id}-ended`}>{t("play.goals.ended")}</h2>
          <ul>
            {ended.map((goal) => (
              <li key={goal.id} className="goals-card">
                <GoalEntry goal={goal} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

function GoalEntry({ goal }: { goal: Goal }) {
  const { t } = useTranslation();
  const period = goalPeriod(goal);

  return (
    <>
      <h3>{goal.title}</h3>
      <p className="goals-description">{goal.description}</p>
      <div className="goals-meta">
        <GoalStatusPill status={goal.status} />
        <span>{t(period.key, period.params)}</span>
      </div>
    </>
  );
}
