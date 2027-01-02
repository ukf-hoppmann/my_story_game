import { useId } from "react";
import { useTranslation } from "react-i18next";
import type { Goal } from "../../../api/types";
import { NewMainQuest } from "../../../components/NewMainQuest/NewMainQuest";
import { startLock } from "../../../features/goals/questModel";
import type { NewMainQuestState } from "../../../features/goals/useNewMainQuest";
import "./QuestEndCard.css";

/** Below the latest passage: the main quest that just ended, and the next one. */
export function QuestEndCard({
  goal,
  trackingOff,
  controller,
}: {
  goal: Goal;
  trackingOff: boolean;
  controller: NewMainQuestState;
}) {
  const { t } = useTranslation();
  const id = useId();
  const title = t(goal.status === "failed" ? "play.newQuest.failed" : "play.newQuest.completed", {
    title: goal.title,
  });

  return (
    <section className="quest-end-card" aria-labelledby={id}>
      <h2 id={id}>{title}</h2>
      {trackingOff ? (
        <p>{t(startLock({ turnRunning: false, trackingOff })!)}</p>
      ) : (
        <>
          <p>{t("play.newQuest.next")}</p>
          <NewMainQuest controller={controller} />
        </>
      )}
    </section>
  );
}
