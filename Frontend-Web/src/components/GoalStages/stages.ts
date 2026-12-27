/** Rules of showing and editing the stages of a goal; the backend checks again. */

export const MAX_STAGES = 3;
export const MAX_TARGET = 5;

interface StageText {
  text: string;
  target: number;
}

/** Whether there is anything to count: more than one stage, or a larger target. */
export function showsCounting(stages: StageText[]): boolean {
  return stages.length > 1 || stages.some((stage) => stage.target > 1);
}

export function hasStageTexts(stages: StageText[]): boolean {
  return stages.every((stage) => stage.text.trim().length > 0);
}
