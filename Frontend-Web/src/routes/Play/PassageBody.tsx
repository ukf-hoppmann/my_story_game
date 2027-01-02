import { Fragment, type ReactNode } from "react";
import { Paragraphs } from "../../components/Paragraphs";
import { lastSection, type Passage, type PassageSection } from "../../features/play/passages";
import type { OpenPrompt } from "../../features/play/openPrompt";
import { PromptStatus } from "../../components/PromptStatus/PromptStatus";
import "./PassageBody.css";

/** The texts of one box: a thin line marks where the story was continued. The
 *  caller marks the box with the `data-turn` of its first text (so the player's
 *  input counts as part of it); every continued text carries its own. */
export function PassageBody({
  passage,
  open,
  lineAction,
  art,
}: {
  passage: Passage;
  /** The continuation being narrated or failed, shown below the last text. */
  open?: OpenPrompt | null;
  /** A small button at the end of a line; it belongs to the text above the line. */
  lineAction?: (section: PassageSection) => ReactNode;
  /** Pictures of one text, shown before it. */
  art?: (section: PassageSection) => ReactNode;
}) {
  return (
    <>
      {passage.sections.map((section, index) => (
        <Fragment key={section.sequence}>
          {index > 0 && <PassageLine>{lineAction?.(passage.sections[index - 1])}</PassageLine>}
          <div data-turn={index > 0 ? section.sequence : undefined}>
            {art?.(section)}
            <Paragraphs text={section.narration} />
          </div>
        </Fragment>
      ))}
      {open && (
        <>
          <PassageLine>{lineAction?.(lastSection(passage))}</PassageLine>
          <div data-open-prompt>
            <PromptStatus prompt={open} />
          </div>
        </>
      )}
    </>
  );
}

function PassageLine({ children }: { children?: ReactNode }) {
  return (
    <div className="passage-line">
      <span role="separator" />
      {children}
    </div>
  );
}
