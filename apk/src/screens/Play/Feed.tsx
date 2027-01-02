// The story as a chat. Every box is its own memoized part: a long story must
// not be drawn again on every typed letter.
import { Fragment, memo } from "react";
import { useTranslation } from "react-i18next";
import type { PlayerInputError, SceneImage, StoryTurn } from "@web/api/types";
import { Paragraphs } from "@web/components/Paragraphs";
import { PromptStatus } from "@web/components/PromptStatus/PromptStatus";
import { lastSection, type Passage } from "@web/features/play/passages";
import { versionsForTurn } from "@web/features/play/sceneImages";
import { ImagePlaceholderIcon, RewindIcon } from "@web/icons";
import { SceneImageMessage } from "./SceneImageMessage";

/** A running or failed turn that is not in the story yet. */
interface Status {
  status: "pending" | "failed";
  error: PlayerInputError | null;
}

function ReplayButton({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <button type="button" className="icon-button bubble-action" aria-label={label} title={label} onClick={onClick}>
      <RewindIcon aria-hidden="true" />
    </button>
  );
}

export interface ExchangeProps {
  runId: string;
  passage: Passage;
  /** All pictures of the run, newest first. */
  images: SceneImage[];
  imagesEnabled: boolean;
  /** The turn a picture is being asked for right now. */
  creatingTurn: number | undefined;
  /** The continuation of this box that runs or failed. */
  continuation: Status | null;
  canReplay: boolean;
  /** The continuation failed and can be told again. */
  canRetry: boolean;
  onReplay: (turn: StoryTurn) => void;
  onRetry: () => void;
  onCreateImage: (turn: number) => void;
  onOpenImage: (turn: number) => void;
}

export const Exchange = memo(function Exchange({
  runId,
  passage,
  images,
  imagesEnabled,
  creatingTurn,
  continuation,
  canReplay,
  canRetry,
  onReplay,
  onRetry,
  onCreateImage,
  onOpenImage,
}: ExchangeProps) {
  const { t } = useTranslation();
  const { sequence, turn } = lastSection(passage);
  const latest = images[0];
  const pictureFailed =
    imagesEnabled && latest?.status === "failed" && passage.sections.some((s) => s.sequence === latest.turn_sequence);
  const creating =
    creatingTurn === sequence || images.some((image) => image.turn_sequence === sequence && image.status === "pending");
  const replayLabel = t("play.replay.button");

  return (
    <div className="exchange" data-turn={passage.sections[0].sequence}>
      {passage.input !== null && (
        <div className="bubble bubble--player">
          <Paragraphs text={passage.input} />
        </div>
      )}
      <div className="bubble bubble--narrator narrator-box">
        {passage.sections.map((section, index) => {
          const above = passage.sections[index - 1]?.turn;
          return (
            <Fragment key={section.sequence}>
              {index > 0 && (
                <div className="bubble-line">
                  <span role="separator" />
                  {canReplay && above && (
                    <ReplayButton label={t("play.replay.sectionAbove")} onClick={() => onReplay(above)} />
                  )}
                </div>
              )}
              <Paragraphs text={section.narration} />
            </Fragment>
          );
        })}
        {continuation && (
          <>
            <div className="bubble-line">
              <span role="separator" />
              {canReplay && turn && (
                <ReplayButton label={t("play.replay.sectionAbove")} onClick={() => onReplay(turn)} />
              )}
            </div>
            <PromptStatus prompt={continuation} />
          </>
        )}
        <span className="narrator-turn">
          {sequence === 0 ? t("app.play.opening") : t("play.turnBadge", { turn: sequence })}
        </span>
      </div>

      {imagesEnabled &&
        passage.sections.map((section) => {
          const newest = versionsForTurn(images, section.sequence)[0];
          const pending =
            creatingTurn === section.sequence ||
            images.some((image) => image.turn_sequence === section.sequence && image.status === "pending");
          return (
            <Fragment key={section.sequence}>
              {newest && <SceneImageMessage runId={runId} image={newest} onOpen={onOpenImage} />}
              {pending && (
                <p className="bubble bubble--narrator narrator-box bubble--note" role="status">
                  {t("play.sceneImage.generating")}
                </p>
              )}
            </Fragment>
          );
        })}
      {pictureFailed && (
        <p className="feed-error">
          {latest.error_message
            ? t("play.sceneImage.failed", { message: latest.error_message })
            : t("play.sceneImage.failedFallback")}
        </p>
      )}

      <div className="bubble-actions">
        {canRetry ? (
          <ReplayButton label={replayLabel} onClick={onRetry} />
        ) : (
          canReplay && turn && <ReplayButton label={replayLabel} onClick={() => onReplay(turn)} />
        )}
        {imagesEnabled && (
          <button
            type="button"
            className="icon-button bubble-action"
            disabled={creating}
            aria-label={t("play.sceneImage.generateForTurn")}
            title={t("play.sceneImage.generateForTurn")}
            onClick={() => onCreateImage(sequence)}
          >
            <ImagePlaceholderIcon aria-hidden="true" />
          </button>
        )}
      </div>
    </div>
  );
});

/** The turn that stands on its own below the story: the player's text and
 *  "wird erzählt…" or why it failed. */
export function OpenTurn({
  text,
  status,
  error,
  onRetry,
}: Status & { text: string | null; onRetry: (() => void) | undefined }) {
  const { t } = useTranslation();
  return (
    <div className="exchange">
      {text !== null && (
        <div className="bubble bubble--player">
          <Paragraphs text={text} />
        </div>
      )}
      <div className="bubble bubble--narrator narrator-box bubble--note">
        <PromptStatus prompt={{ status, error }} />
      </div>
      {onRetry && (
        <div className="bubble-actions">
          <ReplayButton label={t("play.replay.button")} onClick={onRetry} />
        </div>
      )}
    </div>
  );
}
