// Values of the story profile as rows; a tap opens the catalog's options as a
// list from the bottom.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { PromptProfileCatalog } from "@web/api/types";
import { selectedOption } from "@web/components/PromptProfile/selectedOption";
import type { SettingsRow } from "@web/features/storySettings/useStorySettings";
import { ChevronDownIcon } from "@web/icons";
import { formatOptionLabel } from "@web/utils/formatOptionLabel";
import { ChoiceSheet } from "../../ui/Sheet";

export function OptionRows({
  rows,
  catalog,
  profile,
  onSelect,
}: {
  rows: SettingsRow[];
  catalog: PromptProfileCatalog;
  profile: Partial<Record<SettingsRow[1], string | null>>;
  onSelect: (field: SettingsRow[1], value: string) => void;
}) {
  const { t } = useTranslation();
  const [openField, setOpenField] = useState<SettingsRow[1] | null>(null);
  const shown = rows.flatMap(([categoryId, field, label]) => {
    const category = catalog.categories.find((candidate) => candidate.id === categoryId);
    if (!category) return [];
    const unsettable = field === "tone";
    const value = selectedOption(category, profile[field] ?? "", unsettable);
    // Without the catalog's descriptions: they are instructions for the model, pages long.
    const options = category.options.map((option) => ({ value: option.id, label: formatOptionLabel(option.id) }));
    const choices = unsettable ? [{ value: "", label: t("wizard.labels.toneUnset") }, ...options] : options;
    return [{ field, label: t(`wizard.labels.${label}`), value, choices }];
  });
  const opened = shown.find((row) => row.field === openField);

  return (
    <div className="style-rows">
      {shown.map((row) => (
        <button key={row.field} type="button" className="style-row" onClick={() => setOpenField(row.field)}>
          <span className="style-row-text">
            <span>{row.label}</span>
            <span className="style-row-value">
              {row.choices.find((choice) => choice.value === row.value)?.label ?? formatOptionLabel(row.value)}
            </span>
          </span>
          <ChevronDownIcon className="icon-right" aria-hidden="true" />
        </button>
      ))}
      {opened && (
        <ChoiceSheet
          title={opened.label}
          choices={opened.choices}
          selected={opened.value}
          onPick={(value) => onSelect(opened.field, value)}
          onClose={() => setOpenField(null)}
        />
      )}
    </div>
  );
}
