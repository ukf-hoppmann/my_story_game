import { useTranslation } from "react-i18next";
import type { GoalStatus } from "../../api/types";
import "./GoalStatusPill.css";

const LABEL_KEYS: Record<GoalStatus, string> = {
  open: "play.goalStatus.open",
  completed: "play.goalStatus.completed",
  failed: "play.goalStatus.failed",
  abandoned: "play.goalStatus.abandoned",
};

/** The status of a goal as a small labelled pill. */
export function GoalStatusPill({ status }: { status: GoalStatus }) {
  const { t } = useTranslation();
  return <span className={`status-pill status-pill--${status}`}>{t(LABEL_KEYS[status])}</span>;
}
