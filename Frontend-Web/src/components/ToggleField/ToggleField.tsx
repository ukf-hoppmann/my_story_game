import { useId } from "react";
import "../../styles/settingsText.css";
import "./ToggleField.css";

/** A switch as a checkbox with its label and, below it, what it does. */
export function ToggleField({
  label,
  hint,
  checked,
  disabled,
  onChange,
}: {
  label: string;
  hint: string;
  checked: boolean;
  disabled?: boolean;
  onChange: (checked: boolean) => void;
}) {
  const hintId = useId();

  return (
    <>
      <label className="toggle-field">
        <input
          type="checkbox"
          checked={checked}
          disabled={disabled}
          aria-describedby={hintId}
          onChange={(event) => onChange(event.target.checked)}
        />
        <span>{label}</span>
      </label>
      <p id={hintId} className="settings-muted">
        {hint}
      </p>
    </>
  );
}
