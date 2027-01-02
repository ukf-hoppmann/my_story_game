// Everything below the story that leads to the next turn: the suggestions, the
// note of a retelling, refusals, the field and the one button beside it.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ErrorBanner } from "@web/components/ErrorBanner/ErrorBanner";
import { REPLAY_ERROR_KEYS, TURN_ERROR_KEYS } from "@web/features/play/refusalKeys";
import { ArrowRightIcon, ChevronDownIcon, ChevronsRightIcon } from "@web/icons";
import type { PlaySession } from "../../ui/gamePage";
import { ChoiceSheet } from "../../ui/Sheet";
import { useKeyboardOpen } from "../../ui/useKeyboardOpen";

export function Composer({ session, onSend }: { session: PlaySession; onSend: () => void }) {
  const { t } = useTranslation();
  const { input, inputRef, type, pick, activeOption } = session.draft;
  const { replay, turnRunning, offersContinue, canSubmit, continuationOptions: options } = session;
  const keyboard = useKeyboardOpen();
  const [choosing, setChoosing] = useState(false);
  const busy = turnRunning || replay.isSending;
  const showOptions = options.length > 0 && !turnRunning && !(keyboard && input !== "");

  const label = busy
    ? t("play.submitting")
    : replay.target
      ? t("play.replay.confirm")
      : offersContinue
        ? t("play.continue")
        : t("play.submitTurn");

  return (
    <div className="composer">
      <ErrorBanner error={session.submitError} knownCodes={TURN_ERROR_KEYS} fallbackKey="play.errors.generic" className="feed-error" />
      <ErrorBanner error={session.autoImageError} fallbackKey="play.sceneImage.createError" className="feed-error" />

      {replay.target && (
        <div className="composer-replay" role="note">
          <span>
            {t("play.replay.title")}
            {replay.target.laterTurns > 0 && ` – ${t("play.replay.laterTurns", { count: replay.target.laterTurns })}`}
          </span>
          <button type="button" className="app-button" onClick={replay.cancel}>
            {t("common.cancel")}
          </button>
        </div>
      )}
      {replay.target && (
        <ErrorBanner error={replay.error} knownCodes={REPLAY_ERROR_KEYS} fallbackKey="play.replay.errors.generic" className="feed-error" />
      )}

      {showOptions && (
        <button type="button" className="composer-options" aria-haspopup="dialog" onClick={() => setChoosing(true)}>
          {t("app.play.suggestions", { count: options.length })}
          <ChevronDownIcon className="icon-up" aria-hidden="true" />
        </button>
      )}

      <div className="composer-row">
        <textarea
          ref={inputRef}
          rows={1}
          aria-label={t("app.play.action")}
          placeholder={t("play.actionPlaceholder")}
          enterKeyHint="enter"
          value={input}
          disabled={turnRunning}
          onChange={(event) => type(event.target.value)}
        />
        <button
          type="button"
          className={`composer-send${offersContinue ? " composer-send--continue" : ""}`}
          aria-label={label}
          disabled={!canSubmit}
          // The field keeps the keyboard until the turn is on its way.
          onPointerDown={(event) => event.preventDefault()}
          onClick={onSend}
        >
          {offersContinue ? (
            <>
              {t("common.next")}
              <ChevronsRightIcon aria-hidden="true" />
            </>
          ) : (
            <ArrowRightIcon aria-hidden="true" />
          )}
        </button>
      </div>

      {choosing && (
        <ChoiceSheet
          title={t("app.play.suggestionsTitle")}
          choices={options.map((option) => ({ value: option, label: option }))}
          selected={activeOption}
          onPick={pick}
          onClose={() => setChoosing(false)}
        />
      )}
    </div>
  );
}
