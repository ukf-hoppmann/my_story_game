import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import type { SceneImage } from "../../api/types";
import { useZoomPan } from "./useZoomPan";
import { MAX_SCALE } from "./zoomPan";
import "./SceneImageLightbox.css";

/** The scene picture at full size, with the generation details (prompts, model,
 *  seed) folded away underneath for debugging. The picture zooms (mouse wheel,
 *  pinch, `+`/`-`, double click) and pans by dragging. Closes on Escape or a
 *  click on the backdrop. */
export function SceneImageLightbox({
  image,
  imageUrl,
  alt,
  onClose,
}: {
  image: SceneImage;
  imageUrl: string;
  alt: string;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const { view, frameRef, frameHandlers, zoomIn, zoomOut, reset, wasJustDragged } = useZoomPan();

  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      } else if (event.key === "+" || event.key === "=") {
        zoomIn();
      } else if (event.key === "-") {
        zoomOut();
      } else if (event.key === "0") {
        reset();
      }
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [onClose, zoomIn, zoomOut, reset]);

  const refine = image.refine
    ? t("play.sceneImage.debug.refineOn", {
        model: image.refine_model ?? "—",
        strength: image.refine_strength.toFixed(2),
      })
    : t("play.sceneImage.debug.refineOff");

  return (
    <div className="scene-lightbox" onClick={() => !wasJustDragged() && onClose()}>
      <div
        className="scene-lightbox__body"
        role="dialog"
        aria-modal="true"
        aria-label={alt}
        onClick={(event) => event.stopPropagation()}
      >
        <button
          type="button"
          className="scene-lightbox__close"
          aria-label={t("play.sceneImage.close")}
          onClick={onClose}
        >
          ×
        </button>
        <div className="scene-lightbox__frame" ref={frameRef} {...frameHandlers}>
          <div
            className="scene-lightbox__stage"
            style={{ transform: `translate(${view.x}px, ${view.y}px) scale(${view.scale})` }}
          >
            <img className="scene-lightbox__img" src={imageUrl} alt={alt} draggable={false} />
          </div>
        </div>
        <div className="scene-lightbox__zoom" role="group" aria-label={t("play.sceneImage.zoom.group")}>
          <button type="button" aria-label={t("play.sceneImage.zoom.out")} disabled={view.scale <= 1} onClick={zoomOut}>
            −
          </button>
          <button type="button" aria-label={t("play.sceneImage.zoom.reset")} disabled={view.scale <= 1} onClick={reset}>
            {Math.round(view.scale * 100)} %
          </button>
          <button type="button" aria-label={t("play.sceneImage.zoom.in")} disabled={view.scale >= MAX_SCALE} onClick={zoomIn}>
            +
          </button>
        </div>
        <details className="scene-lightbox__debug">
          <summary>{t("play.sceneImage.debug.summary")}</summary>
          <dl>
            <dt>{t("play.sceneImage.debug.prompt")}</dt>
            <dd>{image.prompt ?? "—"}</dd>
            <dt>{t("play.sceneImage.debug.compactPrompt")}</dt>
            <dd>{image.compact_prompt ?? "—"}</dd>
            <dt>{t("play.sceneImage.debug.model")}</dt>
            <dd>{image.model ?? "—"}</dd>
            <dt>{t("play.sceneImage.debug.refine")}</dt>
            <dd>{refine}</dd>
            <dt>{t("play.sceneImage.debug.seed")}</dt>
            <dd>{image.seed}</dd>
            <dt>{t("play.sceneImage.debug.size")}</dt>
            <dd>
              {image.width} × {image.height}
            </dd>
          </dl>
        </details>
      </div>
    </div>
  );
}
