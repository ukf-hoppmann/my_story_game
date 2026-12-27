import { useId } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../Button/Button";
import { MAX_STAGES, MAX_TARGET } from "./stages";
import "./StageFields.css";

const TEXT_MAX_LENGTH = 200;

export interface StageFieldsProps<T extends { text: string; target: number }> {
  stages: T[];
  onChange: (stages: T[]) => void;
  /** A new, empty stage. */
  blank: () => T;
}

/** Text and target of one to three stages, with adding and removing. */
export function StageFields<T extends { text: string; target: number }>({
  stages,
  onChange,
  blank,
}: StageFieldsProps<T>) {
  const { t } = useTranslation();
  const id = useId();
  const change = (index: number, patch: Partial<{ text: string; target: number }>) =>
    onChange(stages.map((stage, position) => (position === index ? { ...stage, ...patch } : stage)));

  return (
    <div className="stage-fields" role="group" aria-label={t("goalStages.heading")}>
      {stages.map((stage, index) => (
        <div className="stage-row" key={index}>
          <div className="stage-text">
            <label htmlFor={`${id}-text-${index}`}>{t("goalStages.text", { number: index + 1 })}</label>
            <input
              id={`${id}-text-${index}`}
              type="text"
              maxLength={TEXT_MAX_LENGTH}
              value={stage.text}
              onChange={(event) => change(index, { text: event.target.value })}
            />
          </div>
          <div className="stage-target">
            <label htmlFor={`${id}-target-${index}`} aria-hidden="true">
              {t("goalStages.target")}
            </label>
            <select
              id={`${id}-target-${index}`}
              aria-label={t("goalStages.targetLabel", { number: index + 1 })}
              value={stage.target}
              onChange={(event) => change(index, { target: Number(event.target.value) })}
            >
              {Array.from({ length: MAX_TARGET }, (_, option) => option + 1).map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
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
      {stages.length < MAX_STAGES && (
        <Button variant="ghost" className="stage-add" onClick={() => onChange([...stages, blank()])}>
          {t("goalStages.add")}
        </Button>
      )}
    </div>
  );
}
