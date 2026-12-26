import type { Ref } from "react";
import { useTranslation } from "react-i18next";
import type { StoryState } from "../../api/types";
import { Paragraphs } from "../../components/Paragraphs";

/** Every summary segment of the story, in order. */
export function Chronicle({
  summaries,
  feedRef,
}: {
  summaries: StoryState["summaries"];
  feedRef: Ref<HTMLDivElement>;
}) {
  const { t } = useTranslation();
  return (
    <div className="play-story-feed play-chronicle" ref={feedRef}>
      {summaries.length === 0 ? (
        <p className="play-status">{t("play.chronicle.empty")}</p>
      ) : (
        summaries.map((segment) => (
          <div className="play-turn" key={segment.through_sequence}>
            <Paragraphs text={segment.text} />
          </div>
        ))
      )}
    </div>
  );
}
