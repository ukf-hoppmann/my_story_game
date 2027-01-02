// The page „Chronik“: every summary of the story on a light page to read, the
// newest in view.
import { useLayoutEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { Paragraphs } from "@web/components/Paragraphs";
import type { GamePageProps } from "../../ui/gamePage";
import "./Chronicle.css";

export function ChroniclePage({ doc }: GamePageProps) {
  const { t } = useTranslation();
  const page = useRef<HTMLDivElement>(null);
  const { summaries } = doc.game_state.story;

  useLayoutEffect(() => {
    if (page.current) page.current.scrollTop = page.current.scrollHeight;
  }, [summaries.length]);

  return (
    <div className="page chronicle-page" ref={page}>
      {summaries.length === 0 ? (
        <p className="chronicle-empty">{t("play.chronicle.empty")}</p>
      ) : (
        summaries.map((segment) => (
          <section className="chronicle-part" key={segment.through_sequence}>
            <Paragraphs text={segment.text} />
          </section>
        ))
      )}
    </div>
  );
}
