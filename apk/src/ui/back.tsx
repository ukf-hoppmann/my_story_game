// Android's back button, in one place: whatever is open registers here; without
// anything open the app goes back a page, and from the first page it is left.
import { createContext, useContext, useEffect, useLayoutEffect, useRef } from "react";

export interface BackStack {
  /** The newest registration is asked first. Returns how to take it back. */
  register(close: () => void): () => void;
  /** What happens with nothing registered; false: there is nowhere to go. */
  setFallback(fallback: (() => boolean) | null): void;
  /** false: nothing took the press, so the app is to be left. */
  press(): boolean;
}

export function createBackStack(): BackStack {
  const open: (() => void)[] = [];
  let fallback: (() => boolean) | null = null;
  return {
    register(close) {
      // Its own entry, so that taking it back never removes another one.
      const entry = () => close();
      open.push(entry);
      return () => {
        const index = open.indexOf(entry);
        if (index >= 0) open.splice(index, 1);
      };
    },
    setFallback(next) {
      fallback = next;
    },
    press() {
      const top = open.at(-1);
      if (top) {
        top();
        return true;
      }
      return fallback?.() ?? false;
    },
  };
}

export const BackContext = createContext<BackStack>(createBackStack());

/** While `close` is given, the back button calls it. For dialogs, lists and
 *  steps inside a page; the one that became active last is asked first. */
export function useBackHandler(close: (() => void) | null | undefined): void {
  const stack = useContext(BackContext);
  const latest = useRef(close);
  useLayoutEffect(() => {
    latest.current = close;
  });
  const active = Boolean(close);
  useEffect(() => {
    if (active) return stack.register(() => latest.current?.());
  }, [stack, active]);
}

/** Does what Android's back button does, for the arrow in a header. */
export function useGoBack(): () => void {
  const stack = useContext(BackContext);
  return () => void stack.press();
}
