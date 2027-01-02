import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { PromptStatus } from "../../components/PromptStatus/PromptStatus";
import { Paragraphs } from "../../components/Paragraphs";
import type { OpenPrompt } from "../../features/play/openPrompt";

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
