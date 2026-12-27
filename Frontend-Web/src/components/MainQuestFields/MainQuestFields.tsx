import { useId } from "react";
import { useTranslation } from "react-i18next";
import type { MainQuest, MainQuestStage } from "../../api/types";
import { StageFields } from "../GoalStages/StageFields";
import { useAutoSizeTextarea } from "../useAutoSizeTextarea";
import "./MainQuestFields.css";

const TITLE_MAX_LENGTH = 120;
const DESCRIPTION_MAX_LENGTH = 1000;

export interface MainQuestFieldsProps {
  quest: MainQuest;
  onTextChange: (field: "title" | "description", value: string) => void;
  onStagesChange: (stages: MainQuestStage[]) => void;
}

/** Title, description and stages of a main quest that is not started yet. */
export function MainQuestFields({ quest, onTextChange, onStagesChange }: MainQuestFieldsProps) {
  const { t } = useTranslation();
  const id = useId();
  const descriptionRef = useAutoSizeTextarea(quest.description);

  return (
    <div className="quest-fields">
      <div>
        <label htmlFor={`${id}-title`}>{t("wizard.mainQuest.title")}</label>
        <input
          id={`${id}-title`}
          type="text"
          maxLength={TITLE_MAX_LENGTH}
          value={quest.title}
          onChange={(event) => onTextChange("title", event.target.value)}
        />
      </div>
      <div>
        <label htmlFor={`${id}-description`}>{t("wizard.mainQuest.description")}</label>
        <textarea
          id={`${id}-description`}
          ref={descriptionRef}
          maxLength={DESCRIPTION_MAX_LENGTH}
          value={quest.description}
          onChange={(event) => onTextChange("description", event.target.value)}
        />
      </div>
      <StageFields stages={quest.stages} blank={() => ({ text: "", target: 1 })} onChange={onStagesChange} />
    </div>
  );
}
