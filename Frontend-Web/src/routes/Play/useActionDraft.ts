import { useState } from "react";
import { useAutoSizeTextarea } from "../../components/useAutoSizeTextarea";

/** The text in the prompt field and the suggestion it came from. `content`
 *  names what else makes the field appear or change (the loaded run). */
export function useActionDraft(content: unknown) {
  const [input, setInput] = useState("");
  const [activeOption, setActiveOption] = useState<string | null>(null);
  const inputRef = useAutoSizeTextarea(input, { content });

  /** The player edits the field. */
  function type(value: string) {
    setInput(value);
    if (value !== activeOption) {
      setActiveOption(null);
    }
  }

  /** Puts another text into the field and drops the suggestion. */
  function replace(value: string) {
    setInput(value);
    setActiveOption(null);
  }

  /** Takes over a suggestion. */
  function pick(option: string) {
    setInput(option);
    setActiveOption(option);
  }

  return { input, activeOption, inputRef, setInput, type, replace, pick };
}
