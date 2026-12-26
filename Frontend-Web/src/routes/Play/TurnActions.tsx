import { useTranslation } from "react-i18next";
import { RewindIcon } from "../../icons";
import { TurnImageButton } from "./SceneArt";

/** "Ab hier neu erzählen" as an icon button at one prompt. */
export function ReplayButton({ onClick }: { onClick: () => void }) {
  const { t } = useTranslation();
  return (
    <button
      type="button"
      className="play-replay-icon"
      title={t("play.replay.button")}
      aria-label={t("play.replay.button")}
      onClick={onClick}
    >
      <RewindIcon aria-hidden="true" />
    </button>
  );
}

/** The buttons below one story turn; without `onReplay` it cannot be retold. */
export function TurnActions({ runId, turn, onReplay }: { runId: string; turn: number; onReplay?: () => void }) {
  return (
    <div className="play-turn-actions">
      <TurnImageButton runId={runId} turn={turn} />
      {onReplay && <ReplayButton onClick={onReplay} />}
    </div>
  );
}
