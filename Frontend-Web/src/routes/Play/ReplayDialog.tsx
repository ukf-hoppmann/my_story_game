import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import "./ReplayDialog.css";

/** Recovery copy for the refusals of "Ab hier neu erzählen" (`ErrorBanner`'s `knownCodes`). */
const REPLAY_ERROR_KEYS: Record<string, string> = {
  not_a_run_member: "play.replay.errors.notAMember",
  input_not_found: "play.replay.errors.inputNotFound",
  run_not_active: "play.errors.runNotActive",
  rewind_multiplayer: "play.replay.errors.multiplayer",
  turn_in_progress: "play.errors.turnInProgress",
  revision_conflict: "play.errors.revisionConflict",
};

/** The dialog behind "Ab hier neu erzählen": the prompt, prefilled and
 *  editable, and how many later turns the replay archives (`laterTurns` is 0
 *  for a failed input, which has none, and then no note is shown). Closes on
 *  Escape, on a click on the backdrop and on "Abbrechen". */
export function ReplayDialog({
  initialText,
  laterTurns,
  busy,
  error,
  onConfirm,
  onCancel,
}: {
  initialText: string;
  laterTurns: number;
  busy: boolean;
  error: unknown;
  onConfirm: (text: string) => void;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [text, setText] = useState(initialText);
  const fieldRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    fieldRef.current?.focus();
  }, []);

  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onCancel();
      }
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [onCancel]);

  const canConfirm = !busy && text.trim().length > 0;

  return (
    <div className="replay-dialog-backdrop" onClick={onCancel}>
      <div
        className="replay-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="replay-dialog-title"
        onClick={(event) => event.stopPropagation()}
      >
        <h2 id="replay-dialog-title">{t("play.replay.title")}</h2>
        <label className="replay-dialog-field">
          <span>{t("play.replay.promptLabel")}</span>
          <textarea
            ref={fieldRef}
            rows={4}
            value={text}
            disabled={busy}
            onChange={(event) => setText(event.target.value)}
          />
        </label>
        {laterTurns > 0 && <p className="replay-dialog-note">{t("play.replay.laterTurns", { count: laterTurns })}</p>}
        {Boolean(error) && (
          <p className="play-error-banner" role="alert">
            <ErrorBanner error={error} knownCodes={REPLAY_ERROR_KEYS} fallbackKey="play.replay.errors.generic" bare />
          </p>
        )}
        <div className="replay-dialog-actions">
          <Button variant="ghost" onClick={onCancel}>
            {t("common.cancel")}
          </Button>
          <Button disabled={!canConfirm} onClick={() => onConfirm(text)}>
            {busy ? t("play.replay.busy") : t("play.replay.confirm")}
          </Button>
        </div>
      </div>
    </div>
  );
}
