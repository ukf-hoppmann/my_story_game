import type { RefObject } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../../components/Button/Button";
import { Chip } from "../../components/Chip/Chip";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { ArrowRightIcon, ChevronDownIcon } from "../../icons";
import type { ReplayTarget } from "./useReplay";

/** Recovery copy for the refusals of "Ab hier neu erzählen" (`ErrorBanner`'s `knownCodes`). */
const REPLAY_ERROR_KEYS: Record<string, string> = {
  not_a_run_member: "play.replay.errors.notAMember",
  input_not_found: "play.replay.errors.inputNotFound",
  run_not_active: "play.errors.runNotActive",
  rewind_multiplayer: "play.replay.errors.multiplayer",
  turn_in_progress: "play.errors.turnInProgress",
  revision_conflict: "play.errors.revisionConflict",
};

/** Recovery copy for the refusals of a turn: a stale run or a concurrent-edit
 *  conflict both need a reload, not just "something went wrong". */
const TURN_ERROR_KEYS: Record<string, string> = {
  run_not_active: "play.errors.runNotActive",
  turn_in_progress: "play.errors.turnInProgress",
  revision_conflict: "play.errors.revisionConflict",
};

/** Everything below the story that leads to the next turn: the suggestions,
 *  the note and refusals of a retelling, the prompt field, submit and
 *  „Weiter“. Shows what it is given and passes events on. */
export function ActionArea({
  input,
  inputRef,
  onInputChange,
  turnRunning,
  canSubmit,
  canContinue,
  onSubmit,
  onContinue,
  submitError,
  options,
  optionsHidden,
  activeOption,
  onToggleOptions,
  onPickOption,
  replayTarget,
  replayError,
  isReplaying,
  onCancelReplay,
}: {
  input: string;
  inputRef: RefObject<HTMLTextAreaElement | null>;
  onInputChange: (value: string) => void;
  turnRunning: boolean;
  canSubmit: boolean;
  canContinue: boolean;
  onSubmit: () => void;
  onContinue: () => void;
  submitError: unknown;
  /** Suggested next moves; a second click on the picked one submits it. */
  options: string[];
  optionsHidden: boolean;
  activeOption: string | null;
  onToggleOptions: () => void;
  onPickOption: (option: string) => void;
  replayTarget: ReplayTarget | null;
  replayError: unknown;
  isReplaying: boolean;
  onCancelReplay: () => void;
}) {
  const { t } = useTranslation();

  return (
    <>
      {Boolean(submitError) && (
        <p className="play-error-banner">
          <ErrorBanner error={submitError} knownCodes={TURN_ERROR_KEYS} fallbackKey="play.errors.generic" bare />
        </p>
      )}

      {options.length > 0 && !turnRunning && (
        <div className="play-continuation">
          <Button
            variant="ghost"
            className="play-continuation-toggle"
            aria-expanded={!optionsHidden}
            icon={<ChevronDownIcon aria-hidden="true" />}
            onClick={onToggleOptions}
          >
            {t("play.continuationToggle", { count: options.length })}
          </Button>
          {!optionsHidden && (
            <div className="play-continuation-chips">
              {options.map((option) => (
                <Chip
                  key={option}
                  selected={option === activeOption}
                  onClick={() => (option === activeOption ? onSubmit() : onPickOption(option))}
                >
                  {option}
                </Chip>
              ))}
            </div>
          )}
        </div>
      )}

      {replayTarget && (
        <div className="play-replay-note" role="note">
          <span>
            {t("play.replay.title")}
            {replayTarget.laterTurns > 0 && ` – ${t("play.replay.laterTurns", { count: replayTarget.laterTurns })}`}
          </span>
          <Button variant="ghost" onClick={onCancelReplay}>
            {t("common.cancel")}
          </Button>
        </div>
      )}

      {Boolean(replayError) && replayTarget && (
        <p className="play-error-banner" role="alert">
          <ErrorBanner
            error={replayError}
            knownCodes={REPLAY_ERROR_KEYS}
            fallbackKey="play.replay.errors.generic"
            bare
          />
        </p>
      )}

      <div className="play-action-row">
        <label className="play-action-input">
          <textarea
            ref={inputRef}
            rows={1}
            placeholder={t("play.actionPlaceholder")}
            value={input}
            disabled={turnRunning}
            onChange={(event) => onInputChange(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                onSubmit();
              }
            }}
          />
        </label>
        <Button icon={<ArrowRightIcon />} disabled={!canSubmit} onClick={onSubmit}>
          {turnRunning || isReplaying
            ? t("play.submitting")
            : replayTarget
              ? t("play.replay.confirm")
              : t("play.submitTurn")}
        </Button>
        <Button variant="ghost" disabled={!canContinue} onClick={onContinue}>
          {t("play.continue")}
        </Button>
      </div>
    </>
  );
}
