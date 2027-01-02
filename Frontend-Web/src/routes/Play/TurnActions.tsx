import { useTranslation } from "react-i18next";
import type { StoryTurn } from "../../api/types";
import { RewindIcon } from "../../icons";
import { lastSection, type Passage, type PassageSection } from "../../features/play/passages";
import { TurnImageButton } from "./SceneArt";

/** What retelling a turn does; `undefined` where it cannot be retold. */
export type ReplayTurn = (turn: StoryTurn) => (() => void) | undefined;

/** "Ab hier neu erzählen" as an icon button at one prompt. `onLine`: the quiet
 *  variant on the line below a text that was continued. */
export function ReplayButton({ onClick, onLine = false }: { onClick: () => void; onLine?: boolean }) {
  const { t } = useTranslation();
  const label = onLine ? t("play.replay.sectionAbove") : t("play.replay.button");
  return (
    <button
      type="button"
      className={onLine ? "passage-line-replay" : "play-replay-icon"}
      title={label}
      aria-label={label}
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

/** The buttons below a passage's box; they belong to its newest text.
 *  `retryFailed` retells a failed continuation of the box instead. */
export function PassageActions({
  runId,
  passage,
  replayTurn,
  retryFailed,
}: {
  runId: string;
  passage: Passage;
  replayTurn: ReplayTurn;
  retryFailed?: () => void;
}) {
  const { sequence, turn } = lastSection(passage);
  return (
    <TurnActions runId={runId} turn={sequence} onReplay={retryFailed ?? (turn ? replayTurn(turn) : undefined)} />
  );
}

/** Retells the text above a line. The opening has no turn, so it cannot be retold. */
export function LineReplayButton({ section, replayTurn }: { section: PassageSection; replayTurn: ReplayTurn }) {
  const onClick = section.turn ? replayTurn(section.turn) : undefined;
  return onClick ? <ReplayButton onClick={onClick} onLine /> : null;
}
