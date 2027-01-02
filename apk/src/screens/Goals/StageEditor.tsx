// „Etappen ändern“: an unsaved draft until it is saved. The back button closes it.
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import type { Goal, GoalStageEdit } from "@web/api/types";
import { StageFields } from "@web/components/GoalStages/StageFields";
import { useBackHandler } from "../../ui/back";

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
  useBackHandler(onClose);
  // It opens below the buttons, which may be at the edge of the screen.
  const form = useRef<HTMLFormElement>(null);
  useEffect(() => {
    form.current?.scrollIntoView?.({ block: "nearest" });
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (await onSave(draft)) onClose();
  }

  return (
    <form ref={form} className="goal-editor" onSubmit={(event) => void submit(event)}>
      <StageFields stages={draft} onChange={setDraft} />
      <div className="goal-actions">
        <button type="submit" className="goal-button goal-button--gold" disabled={disabled}>
          {t("play.goals.stages.save")}
        </button>
        <button type="button" className="goal-button" onClick={onClose}>
          {t("play.goals.stages.cancel")}
        </button>
      </div>
    </form>
  );
}
