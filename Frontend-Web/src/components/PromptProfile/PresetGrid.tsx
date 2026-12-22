import { useTranslation } from "react-i18next";
import type { PromptProfileCatalog } from "../../api/types";
import { isPresetAvailable, STYLE_PRESETS, type StylePresetValues } from "../../features/wizard/stylePresets";
import "./PromptProfile.css";

/** The preset cards; a click hands the preset's five values to `onSelect`. */
export function PresetGrid({
  catalog,
  selectedId,
  onSelect,
}: {
  catalog: PromptProfileCatalog | undefined;
  selectedId: string | undefined;
  onSelect: (values: StylePresetValues) => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="wizard-preset-grid">
      {STYLE_PRESETS.filter((preset) => isPresetAvailable(preset, catalog)).map((preset) => (
        <button
          key={preset.id}
          type="button"
          className={`wizard-preset-card${selectedId === preset.id ? " wizard-preset-card--selected" : ""}`}
          aria-pressed={selectedId === preset.id}
          onClick={() => onSelect(preset.values)}
        >
          <div className="wizard-preset-card-title">{t(`wizard.presets.${preset.id}.label`)}</div>
          <div className="wizard-preset-card-desc">{t(`wizard.presets.${preset.id}.description`)}</div>
        </button>
      ))}
    </div>
  );
}
