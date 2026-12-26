import type { StoryState, StoryTurn } from "../../api/types";
import type { OpenPrompt } from "./PromptEntry";

/** One narrated text inside a passage: the opening (`sequence` 0, no turn) or a turn. */
export interface PassageSection {
  sequence: number;
  narration: string;
  turn: StoryTurn | null;
}

/** What the story shows as one box: a text and everything that only continues
 *  it. `input` is what the player gave for the first text, if anything. */
export interface Passage {
  input: string | null;
  sections: PassageSection[];
}

/** Groups the story into boxes: the opening and every player input start one,
 *  a turn without input continues the box before it. */
export function storyPassages(story: StoryState): Passage[] {
  const passages: Passage[] = [];
  if (story.initialization) {
    passages.push({
      input: null,
      sections: [{ sequence: 0, narration: story.initialization.narration, turn: null }],
    });
  }
  for (const turn of story.turns) {
    const section: PassageSection = { sequence: turn.sequence, narration: turn.narration, turn };
    const previous = passages[passages.length - 1];
    if (turn.player_input === null && previous) {
      previous.sections.push(section);
    } else {
      passages.push({ input: turn.player_input, sections: [section] });
    }
  }
  return passages;
}

/** The newest text of a passage; the buttons below its box belong to it. */
export function lastSection(passage: Passage): PassageSection {
  return passage.sections[passage.sections.length - 1];
}

/** A turn without input belongs to the box it continues, also while it runs or
 *  after it failed; every other open prompt stands on its own. */
export function placeOpenPrompt(passages: Passage[], openPrompt: OpenPrompt | null) {
  const continuation = passages.length > 0 && openPrompt?.text === null ? openPrompt : null;
  return { continuation, separatePrompt: continuation ? null : openPrompt };
}
