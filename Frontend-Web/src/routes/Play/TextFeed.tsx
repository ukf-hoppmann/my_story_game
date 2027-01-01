import type { ReactNode, Ref } from "react";
import { useTranslation } from "react-i18next";
import { PassageBody } from "./PassageBody";
import type { Passage, PassageSection } from "../../features/play/passages";
import type { OpenPrompt } from "../../features/play/openPrompt";

/** The story as flowing text, one box per passage. */
export function TextFeed({
  passages,
  feedRef,
  onScroll,
  continuation,
  tail,
  actions,
  lineAction,
}: {
  passages: Passage[];
  feedRef: Ref<HTMLDivElement>;
  onScroll: () => void;
  /** A running or failed continuation of the last passage. */
  continuation?: OpenPrompt | null;
  /** Rendered after the last passage, e.g. the prompt of a running turn. */
  tail?: ReactNode;
  /** Buttons below a passage's box. */
  actions?: (passage: Passage) => ReactNode;
  /** The small button on the line below a text that was continued. */
  lineAction?: (section: PassageSection) => ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <div className="play-story-feed" ref={feedRef} onScroll={onScroll}>
      {passages.map((passage, index) => (
        <div className="play-turn" data-turn={passage.sections[0].sequence} key={passage.sections[0].sequence}>
          {passage.input !== null && (
            <p className="play-turn-input">{t("play.turnInputPrefix", { input: passage.input })}</p>
          )}
          <PassageBody
            passage={passage}
            open={index === passages.length - 1 ? continuation : null}
            lineAction={lineAction}
          />
          {actions?.(passage)}
        </div>
      ))}
      {tail}
    </div>
  );
}
