import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useCreateSceneImageMutation } from "../../api/apiSlice";
import { Button } from "../../components/Button/Button";
import { ImagePlaceholderIcon } from "../../icons";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { SceneImageView } from "./SceneImageView";
import { useSceneImages, versionsInEffectAt } from "./sceneImages";
import "./SceneArt.css";

const POLL_MS = 2000;

/** The scene picture in the flowing-text view: the picture that is in effect
 *  at `turn` (the newest one without a turn), or a placeholder, plus the
 *  controls to generate a new one. */
export function SceneArt({ runId, name, turn }: { runId: string; name: string; turn?: number }) {
  const { images } = useSceneImages(runId);
  return (
    <>
      <SceneImageView
        runId={runId}
        versions={versionsInEffectAt(images, turn)}
        fallbackAlt={name}
        className="play-scene-art"
      />
      <SceneImageControls runId={runId} />
    </>
  );
}

/** Generating controls — rendered only where the backend reports the feature
 *  as enabled; a disabled or unreachable feature leaves nothing. Also polls
 *  while an image is pending, so it must be mounted exactly once per screen. */
export function SceneImageControls({ runId }: { runId: string }) {
  const { t } = useTranslation();
  const { capabilities, enabled, images, refetch } = useSceneImages(runId);
  const latest = images[0];
  const latestPending = latest?.status === "pending";
  useEffect(() => {
    if (!latestPending) {
      return;
    }
    const timer = setInterval(() => void refetch(), POLL_MS);
    return () => clearInterval(timer);
  }, [latestPending, refetch]);

  const [createSceneImage, createState] = useCreateSceneImageMutation();
  if (!enabled || !capabilities) {
    return null;
  }

  const pending = createState.isLoading || latestPending;
  function handleGenerate() {
    void createSceneImage({ runId });
  }

  return (
    <div className="scene-art-controls">
      <Button variant="ghost" disabled={pending} onClick={handleGenerate}>
        {pending ? t("play.sceneImage.generating") : t("play.sceneImage.generate")}
      </Button>
      <ErrorBanner
        error={createState.error}
        fallbackKey="play.sceneImage.createError"
        className="scene-art-error"
      />
      {latest?.status === "failed" && (
        <p className="scene-art-error">
          {latest.error_message
            ? t("play.sceneImage.failed", { message: latest.error_message })
            : t("play.sceneImage.failedFallback")}
        </p>
      )}
    </div>
  );
}

/** Icon under one story section: generates a new picture for exactly that
 *  turn (0 = the opening). It always makes a new version, also when the turn
 *  already has pictures; those are paged through at the section's picture.
 *  Renders nothing where the feature is off. Does not poll — the
 *  `SceneImageControls` of the screen do, as the list is shared. */
export function TurnImageButton({ runId, turn }: { runId: string; turn: number }) {
  const { t } = useTranslation();
  const { enabled, images } = useSceneImages(runId);
  const [createSceneImage, createState] = useCreateSceneImageMutation();
  if (!enabled) {
    return null;
  }
  const pending =
    createState.isLoading ||
    images.some((image) => image.turn_sequence === turn && image.status === "pending");
  return (
    <>
      <button
        type="button"
        className="play-image-icon"
        disabled={pending}
        aria-label={pending ? t("play.sceneImage.generating") : t("play.sceneImage.generateForTurn")}
        title={pending ? t("play.sceneImage.generating") : t("play.sceneImage.generateForTurn")}
        onClick={() => void createSceneImage({ runId, turnSequence: turn })}
      >
        <ImagePlaceholderIcon aria-hidden="true" />
      </button>
      <ErrorBanner
        error={createState.error}
        fallbackKey="play.sceneImage.createError"
        className="scene-art-error"
      />
    </>
  );
}
