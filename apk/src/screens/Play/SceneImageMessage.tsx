import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { SceneImage } from "@web/api/types";
import { useImageObjectUrl } from "@web/features/play/useImageObjectUrl";
import { useOnline } from "../../ui/useOnline";
import { useSeen } from "./useSeen";

/** A turn's picture as a message of the narrator; loaded once it comes into
 *  view. `image` is the newest version; tapping opens all of them. */
export function SceneImageMessage({
  runId,
  image,
  onOpen,
}: {
  runId: string;
  image: SceneImage;
  onOpen: (turn: number) => void;
}) {
  const { t } = useTranslation();
  const { ref, seen } = useSeen<HTMLButtonElement>();
  const online = useOnline();
  // Without a network nothing is asked for, so a picture that is still missing
  // is asked for again once it is back; one that is there stays.
  const [loaded, setLoaded] = useState(false);
  const url = useImageObjectUrl(runId, seen && (online || loaded) ? image.image_id : undefined);
  if (url && !loaded) setLoaded(true);
  return (
    <button
      ref={ref}
      type="button"
      className="bubble-image"
      aria-label={t("app.play.openImage", { turn: image.turn_sequence })}
      onClick={() => onOpen(image.turn_sequence)}
    >
      {url ? (
        <img src={url} alt={t("play.sceneImage.alt", { turn: image.turn_sequence })} />
      ) : (
        <span className="bubble-image-empty">{t("app.loading")}</span>
      )}
      <span className="bubble-image-foot">
        <span>{t("app.play.sceneImage")}</span>
        <span>{t("play.turnBadge", { turn: image.turn_sequence })}</span>
      </span>
    </button>
  );
}
