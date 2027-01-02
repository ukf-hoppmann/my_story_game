import { useTranslation } from "react-i18next";
import type { PlayerInputError } from "../../api/types";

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
export function PromptStatus({
  prompt,
}: {
  prompt: { status: "pending" | "failed"; error: PlayerInputError | null };
}) {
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
