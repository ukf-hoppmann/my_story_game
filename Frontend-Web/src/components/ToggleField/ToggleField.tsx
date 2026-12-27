import { useId } from "react";
import "../../styles/settingsText.css";
import "./ToggleField.css";

/** A switch as a checkbox with its label and, below it, what it does. Without
 *  `hint` it is the switch alone, for a text that also explains other fields. */
export function ToggleField({
  label,
  hint,
  checked,
  disabled,
  onChange,
}: {
  label: string;
  hint?: string;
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
          aria-describedby={hint ? hintId : undefined}
          onChange={(event) => onChange(event.target.checked)}
        />
        <span>{label}</span>
      </label>
      {hint && (
        <p id={hintId} className="settings-muted">
          {hint}
        </p>
      )}
    </>
  );
}
