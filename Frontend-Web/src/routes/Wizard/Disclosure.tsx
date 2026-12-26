import { useState, type ReactNode } from "react";
import { ChevronDownIcon } from "../../icons";

/** A text button that shows or hides what belongs to it; closed at first. */
export function Disclosure({ label, children }: { label: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);

  return (
    <>
      <button
        type="button"
        className={`wizard-advanced-toggle${open ? " wizard-advanced-toggle--open" : ""}`}
        aria-expanded={open}
        onClick={() => setOpen((current) => !current)}
      >
        {label}
        <ChevronDownIcon />
      </button>
      {open && children}
    </>
  );
}
