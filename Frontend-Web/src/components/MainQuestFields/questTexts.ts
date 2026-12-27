import type { MainQuest } from "../../api/types";
import { hasStageTexts } from "../GoalStages/stages";

/** A main quest needs all its texts before it can begin. */
export function hasQuestTexts({ title, description, stages }: MainQuest): boolean {
  return title.trim().length > 0 && description.trim().length > 0 && hasStageTexts(stages);
}
