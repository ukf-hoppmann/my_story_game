import { ChevronDownIcon } from "@web/icons";
import "./ui.css";

/** A pill that shows or hides what stands below it. */
export function DisclosurePill({ label, open, onToggle }: { label: string; open: boolean; onToggle: () => void }) {
  return (
    <button type="button" className="disclosure-pill" aria-expanded={open} onClick={onToggle}>
      {label}
      <ChevronDownIcon className={open ? undefined : "icon-right"} aria-hidden="true" />
    </button>
  );
}
