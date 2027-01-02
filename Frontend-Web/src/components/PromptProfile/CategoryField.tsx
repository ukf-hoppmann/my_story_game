import { useTranslation } from "react-i18next";
import type { PromptProfileCategory } from "../../api/types";
import { formatOptionLabel } from "../../utils/formatOptionLabel";
import { Chip } from "../Chip/Chip";
import { selectedOption } from "./selectedOption";
import "./PromptProfile.css";

interface CategoryFieldProps {
  category: PromptProfileCategory | undefined;
  label: string;
  value: string;
  onSelect: (optionId: string) => void;
  /** When true, this category is optional: no catalog-default fallback for
   *  display, and an extra always-visible chip lets the user return to an
   *  explicit "unset" state instead of only reaching it by never choosing. */
  allowUnset?: boolean;
}

/** One catalog-backed badge row (Genre, Ton, Prosastil, ...). Renders
 *  nothing until its category has loaded; falls back to the catalog's
 *  default option until the user picks explicitly — unless `allowUnset`,
 *  where an empty value stays visibly unselected instead of defaulting. */
export function CategoryField({ category, label, value, onSelect, allowUnset }: CategoryFieldProps) {
  const { t } = useTranslation();
  if (!category) {
    return null;
  }
  const effective = selectedOption(category, value, allowUnset);

  return (
    <div className="wizard-field">
      <label>{label}</label>
      <div className="wizard-badge-row">
        {allowUnset && (
          <Chip selected={value === ""} onClick={() => onSelect("")}>
            {t("wizard.labels.toneUnset")}
          </Chip>
        )}
        {category.options.map((option) => (
          <Chip
            key={option.id}
            selected={option.id === effective}
            title={option.description}
            onClick={() => onSelect(option.id)}
          >
            {formatOptionLabel(option.id)}
          </Chip>
        ))}
      </div>
    </div>
  );
}
