import { useId } from "react";
import { useTranslation } from "react-i18next";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { MainQuestFields } from "../../components/MainQuestFields/MainQuestFields";
import { editedMainQuest, mainQuestEdited, mainQuestStagesEdited } from "../../features/wizard/wizardSlice";

/** The main quest of the proposal, title, description and targets open to change. Says so when
 *  quests are on but none came; shows nothing without quests. */
export function ProposedMainQuest() {
  const { t } = useTranslation();
  const dispatch = useAppDispatch();
  const id = useId();
  const wizard = useAppSelector((state) => state.wizard);
  const quest = editedMainQuest(wizard);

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
          <MainQuestFields
            quest={quest}
            onTextChange={(field, value) => dispatch(mainQuestEdited({ field, value }))}
            onStagesChange={(stages) => dispatch(mainQuestStagesEdited(stages))}
          />
        </div>
      ) : (
        <p className="wizard-hint">{t("wizard.mainQuest.none")}</p>
      )}
    </div>
  );
}
