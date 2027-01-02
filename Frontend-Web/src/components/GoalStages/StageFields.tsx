import { useContext, useId } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../Button/Button";
import { MAX_TARGET } from "./stages";
import { StageTargetPicker } from "./targetPicker";
import "./StageFields.css";

export interface StageFieldsProps<T extends { text: string; target: number }> {
  stages: T[];
  onChange: (stages: T[]) => void;
}

/** The stages of a quest: the text is fixed, the target can be changed, and all
 *  but the last one can be removed. */
export function StageFields<T extends { text: string; target: number }>({
  stages,
  onChange,
}: StageFieldsProps<T>) {
  const { t } = useTranslation();
  const id = useId();
  const Picker = useContext(StageTargetPicker);
  const targets = Array.from({ length: MAX_TARGET }, (_, option) => option + 1);
  const changeTarget = (index: number, target: number) =>
    onChange(stages.map((stage, position) => (position === index ? { ...stage, target } : stage)));

  return (
    <div className="stage-fields" role="group" aria-label={t("goalStages.heading")}>
      {stages.map((stage, index) => (
        <div className="stage-row" key={index}>
          <div className="stage-text">
            <span className="stage-label">{t("goalStages.text", { number: index + 1 })}</span>
            <p>{stage.text}</p>
          </div>
          <div className="stage-target">
            <label className="stage-label" htmlFor={`${id}-target-${index}`} aria-hidden="true">
              {t("goalStages.target")}
            </label>
            {Picker ? (
              <Picker
                id={`${id}-target-${index}`}
                label={t("goalStages.targetLabel", { number: index + 1 })}
                value={stage.target}
                options={targets}
                onSelect={(target) => changeTarget(index, target)}
              />
            ) : (
              <select
                id={`${id}-target-${index}`}
                aria-label={t("goalStages.targetLabel", { number: index + 1 })}
                value={stage.target}
                onChange={(event) => changeTarget(index, Number(event.target.value))}
              >
                {targets.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            )}
          </div>
          {stages.length > 1 && (
            <Button
              variant="ghost"
              className="stage-remove"
              aria-label={t("goalStages.removeLabel", { number: index + 1 })}
              onClick={() => onChange(stages.filter((_, position) => position !== index))}
            >
              {t("goalStages.remove")}
            </Button>
          )}
        </div>
      ))}
    </div>
  );
}
