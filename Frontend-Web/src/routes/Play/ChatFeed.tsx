import type { ReactNode } from "react";
import type { StoryState, StoryTurn } from "../../api/types";
import { Paragraphs } from "../../components/Paragraphs";
import { TurnImageButton } from "./SceneArt";
import { SceneImageView } from "./SceneImageView";
import { useSceneImages, versionsForTurn } from "./sceneImages";
import "./ChatFeed.css";

/** The story as a chat: the narrator's text as bubbles on the left, the
 *  player's inputs on the right. A turn's scene pictures hang on the
 *  narrator's bubble they were generated for. */
export function ChatFeed({
  runId,
  story,
  name,
  tail,
  turnActions,
}: {
  runId: string;
  story: StoryState;
  name: string;
  /** Rendered after the last turn, e.g. the prompt of a running turn. */
  tail?: ReactNode;
  /** Buttons that belong to one turn's prompt; rendered below its exchange. */
  turnActions?: (turn: StoryTurn) => ReactNode;
}) {
  const { images } = useSceneImages(runId);
  return (
    <>
      {story.initialization && (
        <NarratorBubble
          turn={0}
          runId={runId}
          name={name}
          text={story.initialization.narration}
          versions={versionsForTurn(images, 0)}
        />
      )}
      {story.initialization && (
        <div className="play-turn-actions">
          <TurnImageButton runId={runId} turn={0} />
        </div>
      )}
      {story.turns.map((turn) => (
        <div className="chat-exchange" data-turn={turn.sequence} key={turn.id}>
          {turn.player_input !== null && (
            <div className="chat-row chat-row--player">
              <div className="chat-bubble chat-bubble--player">
                <Paragraphs text={turn.player_input} />
              </div>
            </div>
          )}
          <NarratorBubble
            runId={runId}
            name={name}
            text={turn.narration}
            versions={versionsForTurn(images, turn.sequence)}
          />
          {turnActions?.(turn)}
        </div>
      ))}
      {tail}
    </>
  );
}

function NarratorBubble({
  turn,
  runId,
  name,
  text,
  versions,
}: {
  /** Marks the bubble as the start of this turn, so the feed can tell which turn is on screen. */
  turn?: number;
  runId: string;
  name: string;
  text: string;
  versions: ReturnType<typeof versionsForTurn>;
}) {
  return (
    <div className="chat-row chat-row--narrator" data-turn={turn}>
      <div className="chat-bubble chat-bubble--narrator">
        <SceneImageView
          runId={runId}
          versions={versions}
          fallbackAlt={name}
          className="chat-scene-art"
          hideWhenEmpty
        />
        <Paragraphs text={text} />
      </div>
    </div>
  );
}
