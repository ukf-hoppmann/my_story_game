import { useLayoutEffect, useRef, useState } from "react";

/** The text in the prompt field and the suggestion it came from. `content`
 *  names what else makes the field appear or change (the loaded run). */
export function useActionDraft(content: unknown) {
  const [input, setInput] = useState("");
  const [activeOption, setActiveOption] = useState<string | null>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Grow the field with its content; the CSS max-height caps it and lets the
  // rest scroll. Reset first so the field also shrinks again.
  useLayoutEffect(() => {
    const field = inputRef.current;
    if (!field) {
      return;
    }
    field.style.height = "auto";
    field.style.height = `${field.scrollHeight}px`;
  }, [input, content]);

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
