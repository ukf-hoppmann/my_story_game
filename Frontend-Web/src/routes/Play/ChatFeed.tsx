import type { ReactNode } from "react";
import { Paragraphs } from "../../components/Paragraphs";
import { PassageBody } from "./PassageBody";
import type { Passage, PassageSection } from "../../features/play/passages";
import type { OpenPrompt } from "../../features/play/openPrompt";
import { SceneImageView } from "./SceneImageView";
import { useSceneImages, versionsForTurn } from "../../features/play/sceneImages";
import "./ChatFeed.css";

/** The story as a chat: the narrator's text as bubbles on the left, the
 *  player's inputs on the right. A passage is one bubble, so a continued text
 *  stays in the bubble it continues. A turn's scene pictures hang on the text
 *  they were generated for. */
export function ChatFeed({
  runId,
  passages,
  name,
  continuation,
  tail,
  actions,
  lineAction,
}: {
  runId: string;
  passages: Passage[];
  name: string;
  /** A running or failed continuation of the last passage. */
  continuation?: OpenPrompt | null;
  /** Rendered after the last passage, e.g. the prompt of a running turn. */
  tail?: ReactNode;
  /** Buttons below a passage's bubble. */
  actions?: (passage: Passage) => ReactNode;
  /** The small button on the line below a text that was continued. */
  lineAction?: (section: PassageSection) => ReactNode;
}) {
  const { images } = useSceneImages(runId);
  return (
    <>
      {passages.map((passage, index) => (
        <div className="chat-exchange" data-turn={passage.sections[0].sequence} key={passage.sections[0].sequence}>
          {passage.input !== null && (
            <div className="chat-row chat-row--player">
              <div className="chat-bubble chat-bubble--player">
                <Paragraphs text={passage.input} />
              </div>
            </div>
          )}
          <div className="chat-row chat-row--narrator">
            <div className="chat-bubble chat-bubble--narrator">
              <PassageBody
                passage={passage}
                open={index === passages.length - 1 ? continuation : null}
                lineAction={lineAction}
                art={(section) => (
                  <SceneImageView
                    runId={runId}
                    versions={versionsForTurn(images, section.sequence)}
                    fallbackAlt={name}
                    className="chat-scene-art"
                    hideWhenEmpty
                  />
                )}
              />
            </div>
          </div>
          {actions?.(passage)}
        </div>
      ))}
      {tail}
    </>
  );
}
