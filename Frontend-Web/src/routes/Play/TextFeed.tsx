import type { ReactNode, Ref } from "react";
import { useTranslation } from "react-i18next";
import type { StoryState, StoryTurn } from "../../api/types";
import { Paragraphs } from "../../components/Paragraphs";
import { TurnActions } from "./TurnActions";

/** The story as flowing text. */
export function TextFeed({
  runId,
  story,
  feedRef,
  onScroll,
  replayTurn,
  tail,
}: {
  runId: string;
  story: StoryState;
  feedRef: Ref<HTMLDivElement>;
  onScroll: () => void;
  /** What retelling a turn does; `undefined` where it cannot be retold. */
  replayTurn: (turn: StoryTurn) => (() => void) | undefined;
  /** Rendered after the last turn, e.g. the prompt of a running turn. */
  tail?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <div className="play-story-feed" ref={feedRef} onScroll={onScroll}>
      {story.initialization && (
        <div className="play-turn" data-turn={0}>
          <Paragraphs text={story.initialization.narration} />
          <TurnActions runId={runId} turn={0} />
        </div>
      )}
      {story.turns.map((turn) => (
        <div className="play-turn" data-turn={turn.sequence} key={turn.id}>
          {turn.player_input !== null && (
            <p className="play-turn-input">{t("play.turnInputPrefix", { input: turn.player_input })}</p>
          )}
          <Paragraphs text={turn.narration} />
          <TurnActions runId={runId} turn={turn.sequence} onReplay={replayTurn(turn)} />
        </div>
      ))}
      {tail}
    </div>
  );
}
