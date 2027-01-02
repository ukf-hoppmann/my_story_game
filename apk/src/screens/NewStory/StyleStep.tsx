import { useTranslation } from "react-i18next";
import type { PromptProfileCatalog } from "@web/api/types";
import { PresetGrid } from "@web/components/PromptProfile/PresetGrid";
import { matchingPresetId, type StylePresetValues } from "@web/components/PromptProfile/stylePresets";
import { ToggleField } from "@web/components/ToggleField/ToggleField";
import { useWizardDispatch, useWizardSelector } from "@web/features/wizard/hooks";
import { fieldChanged, questsToggled, type WizardTextField } from "@web/features/wizard/wizardSlice";
import { ChevronDownIcon } from "@web/icons";
import { CategoryRow } from "./parts";

const CUSTOM: { id: string; field: WizardTextField & keyof StylePresetValues; label: string }[] = [
  { id: "prose_style", field: "proseStyle", label: "wizard.labels.proseStyle" },
  { id: "pacing", field: "pacing", label: "wizard.labels.pacing" },
  { id: "length", field: "length", label: "wizard.labels.length" },
  { id: "consequence", field: "consequence", label: "wizard.labels.consequence" },
  { id: "challenge", field: "challenge", label: "wizard.labels.challenge" },
];

export function StyleStep({
  catalog,
  customOpen,
  onToggleCustom,
}: {
  catalog: PromptProfileCatalog;
  customOpen: boolean;
  onToggleCustom: () => void;
}) {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const wizard = useWizardSelector((state) => state.wizard);

  return (
    <>
      <PresetGrid
        catalog={catalog}
        selectedId={matchingPresetId(wizard)}
        onSelect={(values) =>
          Object.entries(values).forEach(([field, value]) =>
            dispatch(fieldChanged({ field: field as keyof StylePresetValues, value })),
          )
        }
      />
      <button type="button" className="new-pill" aria-expanded={customOpen} onClick={onToggleCustom}>
        {t("app.newStory.customCombo")}
        <ChevronDownIcon className={customOpen ? undefined : "icon-right"} aria-hidden="true" />
      </button>
      {customOpen && (
        <div className="new-rows">
          {CUSTOM.map(({ id, field, label }) => (
            <CategoryRow
              key={id}
              catalog={catalog}
              id={id}
              label={t(label)}
              value={wizard[field]}
              onSelect={(value) => dispatch(fieldChanged({ field, value }))}
            />
          ))}
        </div>
      )}
      <div className="new-quests">
        <ToggleField
          label={t("quests.label")}
          hint={t("wizard.questsHint")}
          checked={wizard.questsEnabled}
          onChange={(checked) => dispatch(questsToggled(checked))}
        />
      </div>
    </>
  );
}
