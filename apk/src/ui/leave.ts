// Holding back a change of page while something is unsaved. A page says so with
// `useLeaveGuard`; whoever changes the page goes through `useLeave`. The back
// button and the arrow in a head are covered by the guard itself.
import { createContext, useContext, useEffect, useRef, useState } from "react";
import { useBackHandler, useGoBack } from "./back";

type Proceed = () => void;

export interface LeaveStack {
  /** `ask` gets what would happen. Returns how to take the guard back. */
  register(ask: (proceed: Proceed) => void): () => void;
  /** Goes on at once, or hands `proceed` to the guard. */
  leave(proceed: Proceed): void;
}

export function createLeaveStack(): LeaveStack {
  const guards: ((proceed: Proceed) => void)[] = [];
  return {
    register(ask) {
      const entry = (proceed: Proceed) => ask(proceed);
      guards.push(entry);
      return () => {
        const index = guards.indexOf(entry);
        if (index >= 0) guards.splice(index, 1);
      };
    },
    leave(proceed) {
      const top = guards.at(-1);
      if (top) top(proceed);
      else proceed();
    },
  };
}

export const LeaveContext = createContext<LeaveStack>(createLeaveStack());

/** For a change of page that no back button causes, e.g. the bar of a game. */
export function useLeave(): (proceed: Proceed) => void {
  const stack = useContext(LeaveContext);
  return (proceed) => stack.leave(proceed);
}

export interface LeaveQuestion {
  /** Whether to ask now: „verwerfen oder bleiben?“ */
  asking: boolean;
  stay: () => void;
  /** Drops what is unsaved and does what was held back. */
  leave: () => void;
}

/** While `dirty`, leaving the page asks first. `discard` has to make `dirty`
 *  false; only then the held back change happens. */
export function useLeaveGuard(dirty: boolean, discard: () => void): LeaveQuestion {
  const stack = useContext(LeaveContext);
  const goBack = useGoBack();
  const [held, setHeld] = useState<{ proceed: Proceed } | null>(null);
  const agreed = useRef<Proceed | null>(null);

  useEffect(() => {
    if (dirty) return stack.register((proceed) => setHeld({ proceed }));
  }, [stack, dirty]);
  useBackHandler(dirty ? () => setHeld({ proceed: goBack }) : null);

  // After the commit in which `dirty` went, so the guard no longer holds it back.
  useEffect(() => {
    if (dirty || !agreed.current) return;
    const proceed = agreed.current;
    agreed.current = null;
    proceed();
  }, [dirty]);

  return {
    asking: dirty && held !== null,
    stay: () => setHeld(null),
    leave: () => {
      if (!held) return;
      agreed.current = held.proceed;
      setHeld(null);
      discard();
    },
  };
}
