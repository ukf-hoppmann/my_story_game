import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import type { Goal, GoalStageEdit } from "../../../api/types";
import { Button } from "../../../components/Button/Button";
import { StageFields } from "../../../components/GoalStages/StageFields";
import { hasStageTexts } from "../../../components/GoalStages/stages";

/** The form of „Etappen ändern“: an unsaved draft until it is saved. */
export function StageEditor({
  goal,
  disabled,
  onSave,
  onClose,
}: {
  goal: Goal;
  disabled: boolean;
  onSave: (stages: GoalStageEdit[]) => Promise<boolean>;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const [draft, setDraft] = useState<GoalStageEdit[]>(() =>
    goal.stages.map(({ text, target }, position) => ({ text, target, keeps: position })),
  );

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (await onSave(draft)) {
      onClose();
    }
  }

  return (
    <form className="goals-editor" onSubmit={(event) => void submit(event)}>
      <StageFields stages={draft} onChange={setDraft} blank={() => ({ text: "", target: 1, keeps: null })} />
      <div className="goals-actions">
        <Button type="submit" disabled={disabled || !hasStageTexts(draft)}>
          {t("play.goals.stages.save")}
        </Button>
        <Button variant="ghost" onClick={onClose}>
          {t("play.goals.stages.cancel")}
        </Button>
      </div>
    </form>
  );
}
