import { useTranslation } from "react-i18next";
import { ImagePlaceholderIcon } from "../../icons";
import { useSceneImages, versionsInEffectAt } from "./sceneImages";
import { useImageObjectUrl } from "./useImageObjectUrl";
import "./ChatBackground.css";

/** The slider value at which the chat looks as it always did: nothing of the
 *  background shines through. */
export const DEFAULT_CHAT_OPACITY = 100;

/** The scene picture in effect at `turn` (the newest one without a turn), laid
 *  behind the chat. Renders nothing while the run has no ready picture. */
export function ChatBackgroundLayer({ runId, turn }: { runId: string; turn?: number }) {
  const { images } = useSceneImages(runId);
  const picture = versionsInEffectAt(images, turn)[0];
  const url = useImageObjectUrl(runId, picture?.image_id);
  if (!url) {
    return null;
  }
  return <img className="chat-background" data-testid="chat-background" src={url} alt="" aria-hidden="true" />;
}

/** The chat header's background switch and, while it is on, the slider for
 *  how much of the chat (bubbles, text, panel) stays visible: 0 hides it, 100
 *  is the usual chat. Renders nothing while the run has no ready picture. */
export function ChatBackgroundControls({
  runId,
  active,
  opacity,
  onActiveChange,
  onOpacityChange,
}: {
  runId: string;
  active: boolean;
  opacity: number;
  onActiveChange: (active: boolean) => void;
  onOpacityChange: (opacity: number) => void;
}) {
  const { t } = useTranslation();
  const { images } = useSceneImages(runId);
  if (versionsInEffectAt(images).length === 0) {
    return null;
  }
  return (
    <div className="chat-background-controls">
      <button
        type="button"
        className="chat-background-toggle"
        aria-pressed={active}
        aria-label={t("play.chatBackground.toggle")}
        title={t("play.chatBackground.toggle")}
        onClick={() => onActiveChange(!active)}
      >
        <ImagePlaceholderIcon aria-hidden="true" />
      </button>
      {active && (
        <input
          type="range"
          className="chat-background-slider"
          min={0}
          max={100}
          step={1}
          value={opacity}
          aria-label={t("play.chatBackground.opacity")}
          title={t("play.chatBackground.opacity")}
          onChange={(event) => onOpacityChange(Number(event.target.value))}
        />
      )}
    </div>
  );
}
