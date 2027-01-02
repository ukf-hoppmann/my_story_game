// A turn's pictures at full size: zoom, swipe between the versions, remove.
import { useRef, useState, type PointerEvent } from "react";
import { useTranslation } from "react-i18next";
import { useArchiveSceneImageMutation } from "@web/api/apiSlice";
import type { SceneImage } from "@web/api/types";
import { ErrorBanner } from "@web/components/ErrorBanner/ErrorBanner";
import { useImageObjectUrl } from "@web/features/play/useImageObjectUrl";
import { useZoomPan } from "@web/features/play/useZoomPan";
import { CloseIcon, TrashIcon } from "@web/icons";
import { useBackHandler } from "../../ui/back";
import { ConfirmSheet } from "../../ui/Sheet";
import { swipeStep } from "./swipe";

export function Lightbox({
  runId,
  versions,
  onClose,
}: {
  runId: string;
  /** Newest first, at least one. */
  versions: SceneImage[];
  onClose: () => void;
}) {
  const { t } = useTranslation();
  useBackHandler(onClose);
  const [picked, setPicked] = useState(0);
  const index = Math.min(picked, versions.length - 1);
  const image = versions[index];
  const url = useImageObjectUrl(runId, image.image_id);
  const { view, frameRef, frameHandlers, reset } = useZoomPan();
  const [archive, archiveState] = useArchiveSceneImageMutation();
  const [asking, setAsking] = useState(false);

  /** 1: the older version, -1: the newer one. */
  function page(step: number) {
    const next = index + step;
    if (next < 0 || next >= versions.length) return;
    setPicked(next);
    reset();
  }

  // One finger on the unzoomed picture swipes; anything else zooms or pans.
  const swipe = useRef<{ fingers: Set<number>; start: { x: number; y: number } | null }>({ fingers: new Set(), start: null });
  const handlers = {
    ...frameHandlers,
    onPointerDown(event: PointerEvent<HTMLDivElement>) {
      const { fingers } = swipe.current;
      fingers.add(event.pointerId);
      swipe.current.start = fingers.size === 1 && view.scale === 1 ? { x: event.clientX, y: event.clientY } : null;
      frameHandlers.onPointerDown(event);
    },
    onPointerUp(event: PointerEvent<HTMLDivElement>) {
      const { fingers, start } = swipe.current;
      fingers.delete(event.pointerId);
      swipe.current.start = null;
      frameHandlers.onPointerUp(event);
      if (start && fingers.size === 0) page(swipeStep(event.clientX - start.x, event.clientY - start.y));
    },
    onPointerCancel(event: PointerEvent<HTMLDivElement>) {
      swipe.current.fingers.delete(event.pointerId);
      swipe.current.start = null;
      frameHandlers.onPointerCancel(event);
    },
  };

  const title = t("app.play.imageTitle", { turn: image.turn_sequence });
  return (
    <div className="lightbox" role="dialog" aria-modal="true" aria-label={title}>
      <header>
        <button type="button" className="icon-button" aria-label={t("play.sceneImage.close")} onClick={onClose}>
          <CloseIcon aria-hidden="true" />
        </button>
        <h2>{title}</h2>
      </header>
      <div className="lightbox-frame" ref={frameRef} {...handlers}>
        <div className="lightbox-stage" style={{ transform: `translate(${view.x}px, ${view.y}px) scale(${view.scale})` }}>
          {url && <img src={url} alt={t("play.sceneImage.alt", { turn: image.turn_sequence })} draggable={false} />}
        </div>
      </div>
      {versions.length > 1 && (
        <p className="lightbox-count" role="status">
          {t("app.play.imageCount", { current: versions.length - index, total: versions.length })}
          {/* The same without swiping, for a screen reader or a keyboard. */}
          <button type="button" className="only-read" disabled={index >= versions.length - 1} onClick={() => page(1)}>
            {t("play.sceneImage.olderVersion")}
          </button>
          <button type="button" className="only-read" disabled={index <= 0} onClick={() => page(-1)}>
            {t("play.sceneImage.newerVersion")}
          </button>
        </p>
      )}
      <ErrorBanner error={archiveState.error} fallbackKey="play.sceneImage.removeError" className="lightbox-error" />
      <footer>
        <button type="button" disabled={archiveState.isLoading} onClick={() => setAsking(true)}>
          <TrashIcon aria-hidden="true" />
          {t("common.remove")}
        </button>
      </footer>
      {asking && (
        <ConfirmSheet
          title={t("app.play.removeImage")}
          message={t("app.play.removeImageHint")}
          confirmLabel={t("common.remove")}
          onConfirm={() => void archive({ runId, imageId: image.image_id })}
          onClose={() => setAsking(false)}
        />
      )}
    </div>
  );
}
