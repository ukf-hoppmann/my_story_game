import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import type { PlayerInputError, PlayerInputStatus } from "../../api/types";
import { Paragraphs } from "../../components/Paragraphs";

/** An input of the player whose turn is not in the story yet: it is being
 *  narrated (`pending`) or it failed. */
export interface OpenPrompt {
  /** `null` when the story continues without an input: no player line then. */
  text: string | null;
  status: Extract<PlayerInputStatus, "pending" | "failed">;
  error: PlayerInputError | null;
}

export const MODEL_TIMEOUT_KIND = "model_timeout";

/** The message of a failed prompt: a timeout names its limit, anything else
 *  shows the backend's own message. */
function failureText(error: PlayerInputError | null, t: ReturnType<typeof useTranslation>["t"]): string {
  if (error?.kind === MODEL_TIMEOUT_KIND && error.timeout_seconds !== null) {
    return t("play.turn.timeout", { seconds: error.timeout_seconds });
  }
  if (error?.message) {
    return t("errors.backendError", { message: error.message });
  }
  return t("play.errors.generic");
}

/** "wird erzählt…" while the turn runs, the failure once it failed. */
export function PromptStatus({ prompt }: { prompt: OpenPrompt }) {
  const { t } = useTranslation();
  return prompt.status === "pending" ? (
    <p className="play-turn-status" role="status">
      {t("play.turn.narrating")}
    </p>
  ) : (
    <p className="play-turn-failure" role="alert">
      {failureText(prompt.error, t)}
    </p>
  );
}

/** The prompt of a turn that is still running or failed, shown at the end of
 *  the story: the player's text plus "wird erzählt…" or the failure. A
 *  continuation of the last text is shown in that text's box instead
 *  (`PassageBody`).
 *
 *  `actions` is the slot for buttons that belong to this prompt (a later
 *  "Ab hier neu erzählen" hangs there); it renders below the status in the
 *  text feed and below the player bubble in the chat feed. */
export function PromptEntry({
  prompt,
  variant,
  actions,
}: {
  prompt: OpenPrompt;
  variant: "text" | "chat";
  actions?: ReactNode;
}) {
  const { t } = useTranslation();
  const status = <PromptStatus prompt={prompt} />;
  const actionRow = actions ? <div className="play-turn-actions">{actions}</div> : null;

  if (variant === "chat") {
    return (
      <div className="chat-exchange" data-open-prompt>
        {prompt.text !== null && (
          <div className="chat-row chat-row--player">
            <div className="chat-bubble chat-bubble--player">
              <Paragraphs text={prompt.text} />
            </div>
          </div>
        )}
        <div className="chat-row chat-row--narrator">
          <div className="chat-bubble chat-bubble--narrator">{status}</div>
        </div>
        {actionRow}
      </div>
    );
  }
  return (
    <div className="play-turn play-turn--open" data-open-prompt>
      {prompt.text !== null && (
        <p className="play-turn-input">{t("play.turnInputPrefix", { input: prompt.text })}</p>
      )}
      {status}
      {actionRow}
    </div>
  );
}
