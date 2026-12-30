import type { MainQuest } from "../../api/types";

/** A main quest needs a title and a description before it can begin. */
export function hasQuestTexts({ title, description }: MainQuest): boolean {
  return title.trim().length > 0 && description.trim().length > 0;
}
