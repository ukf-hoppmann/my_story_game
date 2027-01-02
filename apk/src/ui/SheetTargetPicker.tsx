// The target of a quest stage as a list from the bottom, for the website's
// `StageFields` (see `StageTargetPicker` in components/GoalStages).
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { TargetPickerProps } from "@web/components/GoalStages/targetPicker";
import { ChevronDownIcon } from "@web/icons";
import { ChoiceSheet } from "./Sheet";
import "./ui.css";

export function SheetTargetPicker({ id, label, value, options, onSelect }: TargetPickerProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" id={id} className="target-button" aria-label={`${label}: ${value}`} onClick={() => setOpen(true)}>
        {value}
        <ChevronDownIcon aria-hidden="true" />
      </button>
      {open && (
        <ChoiceSheet
          title={t("app.goals.chooseTarget")}
          choices={options.map((option) => ({ value: String(option), label: String(option) }))}
          selected={String(value)}
          onPick={(picked) => onSelect(Number(picked))}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  );
}
