import { useId } from "react";
import { useTranslation } from "react-i18next";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { StageFields } from "../../components/GoalStages/StageFields";
import { useAutoSizeTextarea } from "../../components/useAutoSizeTextarea";
import { editedMainQuest, mainQuestEdited, mainQuestStagesEdited } from "../../features/wizard/wizardSlice";

const TITLE_MAX_LENGTH = 120;
const DESCRIPTION_MAX_LENGTH = 1000;

/** The main quest of the proposal, texts and stages open to change. Says so when
 *  quests are on but none came; shows nothing without quests. */
export function ProposedMainQuest() {
  const { t } = useTranslation();
  const dispatch = useAppDispatch();
  const id = useId();
  const wizard = useAppSelector((state) => state.wizard);
  const quest = editedMainQuest(wizard);
  const descriptionRef = useAutoSizeTextarea(quest?.description ?? "");

  if (!quest && !wizard.questsEnabled) {
    return null;
  }

  return (
    <div className="wizard-field wizard-quest" role="group" aria-labelledby={`${id}-heading`}>
      <span id={`${id}-heading`} className="wizard-group-label">
        {t("wizard.mainQuest.heading")}
      </span>
      {quest ? (
        <div className="wizard-character-draft">
          <div className="wizard-field">
            <label htmlFor={`${id}-title`}>{t("wizard.mainQuest.title")}</label>
            <input
              id={`${id}-title`}
              type="text"
              maxLength={TITLE_MAX_LENGTH}
              value={quest.title}
              onChange={(event) => dispatch(mainQuestEdited({ field: "title", value: event.target.value }))}
            />
          </div>
          <div className="wizard-field">
            <label htmlFor={`${id}-description`}>{t("wizard.mainQuest.description")}</label>
            <textarea
              id={`${id}-description`}
              ref={descriptionRef}
              maxLength={DESCRIPTION_MAX_LENGTH}
              value={quest.description}
              onChange={(event) => dispatch(mainQuestEdited({ field: "description", value: event.target.value }))}
            />
          </div>
          <StageFields
            stages={quest.stages}
            blank={() => ({ text: "", target: 1 })}
            onChange={(stages) => dispatch(mainQuestStagesEdited(stages))}
          />
        </div>
      ) : (
        <p className="wizard-hint">{t("wizard.mainQuest.none")}</p>
      )}
    </div>
  );
}
