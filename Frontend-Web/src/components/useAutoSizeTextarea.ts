import { useLayoutEffect, useRef } from "react";

/** Ref for a textarea whose height follows its text; the CSS max-height caps
 *  it and lets the rest scroll. The field is fitted when it appears (again)
 *  and when `value` or `content` change, so a height the user dragged stays
 *  until then. `content` names what else changes the needed height;
 *  `extraHeight` is added in pixels. Call it in the component whose render
 *  makes the field appear. */
export function useAutoSizeTextarea(
  value: string,
  { content, extraHeight = 0 }: { content?: unknown; extraHeight?: number } = {},
) {
  const ref = useRef<HTMLTextAreaElement>(null);
  const fitted = useRef<{ field: HTMLTextAreaElement; value: string; content: unknown } | null>(null);

  // Without dependencies on purpose: a ref does not say when the field is new.
  useLayoutEffect(() => {
    const field = ref.current;
    const last = fitted.current;
    fitted.current = field && { field, value, content };
    if (!field || (field === last?.field && value === last.value && content === last.content)) {
      return;
    }
    // Reset first so the field also shrinks again.
    field.style.height = "auto";
    field.style.height = `${field.scrollHeight + extraHeight}px`;
  });

  return ref;
}
