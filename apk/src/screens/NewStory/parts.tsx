// Pieces the steps share: a row that opens a list, a selection from the
// catalog, and the bar with the next action.
import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import type { PromptProfileCatalog } from "@web/api/types";
import { ChevronDownIcon } from "@web/icons";
import { formatOptionLabel } from "@web/utils/formatOptionLabel";
import { ChoiceSheet } from "../../ui/Sheet";

export function Row({ label, value, onClick }: { label: string; value: string; onClick: () => void }) {
  return (
    <button type="button" className="new-row" onClick={onClick}>
      <span className="new-row-label">{label}</span>
      <span className="new-row-value">{value}</span>
      <ChevronDownIcon className="icon-right" aria-hidden="true" />
    </button>
  );
}

/** One category of the catalog as a row; nothing when the catalog has none.
 *  With `allowUnset` an empty value is a choice of its own (the tone). */
export function CategoryRow({
  catalog,
  id,
  label,
  value,
  onSelect,
  allowUnset,
}: {
  catalog: PromptProfileCatalog;
  id: string;
  label: string;
  value: string;
  onSelect: (optionId: string) => void;
  allowUnset?: boolean;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const category = catalog.categories.find((candidate) => candidate.id === id);
  if (!category) return null;

  const selected = allowUnset ? value : value || category.default_option_id;
  const unset = t("wizard.labels.toneUnset");
  const choices = category.options.map((option) => ({ value: option.id, label: formatOptionLabel(option.id) }));
  if (allowUnset) choices.unshift({ value: "", label: unset });

  return (
    <>
      <Row label={label} value={selected ? formatOptionLabel(selected) : unset} onClick={() => setOpen(true)} />
      {open && (
        <ChoiceSheet title={label} choices={choices} selected={selected} onPick={onSelect} onClose={() => setOpen(false)} />
      )}
    </>
  );
}

export function ActionBar({ children, reason }: { children: ReactNode; reason?: ReactNode }) {
  return (
    <footer className="new-actions">
      {reason}
      <div className="new-actions-row">{children}</div>
    </footer>
  );
}
