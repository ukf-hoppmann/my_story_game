// Lists and questions that come up from the bottom. They stay inside the app's
// view (no portal), so the lock covers them, and the back button closes them.
import { useEffect, useId, useRef, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { useBackHandler } from "./back";
import "./ui.css";

export function Sheet({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const id = useId();
  const panel = useRef<HTMLDivElement>(null);
  useBackHandler(onClose);
  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    panel.current?.focus();
    return () => before?.focus();
  }, []);

  return (
    <div className="sheet-backdrop" onClick={onClose}>
      <div
        ref={panel}
        className="sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby={id}
        tabIndex={-1}
        onClick={(event) => event.stopPropagation()}
      >
        <h2 id={id}>{title}</h2>
        {children}
      </div>
    </div>
  );
}

export interface Choice<T extends string> {
  value: T;
  label: string;
  /** A second, quieter line. */
  hint?: string;
}

/** A selection among several values; picking one closes it. */
export function ChoiceSheet<T extends string>({
  title,
  choices,
  selected,
  onPick,
  onClose,
}: {
  title: string;
  choices: Choice<T>[];
  selected?: T | null;
  onPick: (value: T) => void;
  onClose: () => void;
}) {
  return (
    <Sheet title={title} onClose={onClose}>
      <ul className="sheet-choices">
        {choices.map((choice) => (
          <li key={choice.value}>
            <button
              type="button"
              aria-pressed={choice.value === selected}
              onClick={() => {
                onPick(choice.value);
                onClose();
              }}
            >
              <span>{choice.label}</span>
              {choice.hint && <small>{choice.hint}</small>}
            </button>
          </li>
        ))}
      </ul>
    </Sheet>
  );
}

/** "Really?" before something that cannot simply be taken back. */
export function ConfirmSheet({
  title,
  message,
  confirmLabel,
  cancelLabel,
  onConfirm,
  onClose,
}: {
  title: string;
  message?: string;
  confirmLabel: string;
  /** Says what staying means where "Abbrechen" would not. */
  cancelLabel?: string;
  onConfirm: () => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Sheet title={title} onClose={onClose}>
      {message && <p className="sheet-message">{message}</p>}
      <div className="sheet-actions">
        <button
          type="button"
          className="app-button app-button--wine"
          onClick={() => {
            onConfirm();
            onClose();
          }}
        >
          {confirmLabel}
        </button>
        <button type="button" className="app-button" onClick={onClose}>
          {cancelLabel ?? t("common.cancel")}
        </button>
      </div>
    </Sheet>
  );
}
