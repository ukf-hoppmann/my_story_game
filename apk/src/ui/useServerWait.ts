import { useEffect, useState } from "react";
import { waitingView, type WaitingView } from "./waiting";

const TICK_MS = 1_000;
const ASK_AGAIN_EVERY_TICKS = 5;

/**
 * Waiting for the backend's first answer: asks again every few seconds while it
 * fails (`ask` is set then) and names what to show. `ask` must be stable.
 */
export function useServerWait(online: boolean, ask: (() => void) | undefined): { view: WaitingView; restart: () => void } {
  const [ticks, setTicks] = useState(0);
  const view = waitingView(online, ticks * TICK_MS);

  useEffect(() => {
    if (!online) return;
    const timer = setInterval(() => setTicks((before) => before + 1), TICK_MS);
    return () => clearInterval(timer);
  }, [online]);

  useEffect(() => {
    if (ask && online && ticks > 0 && ticks % ASK_AGAIN_EVERY_TICKS === 0 && view !== "unreachable") ask();
    // Asking is due once per tick, not whenever the answer state changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ticks]);

  return {
    view,
    restart: () => {
      setTicks(0);
      ask?.();
    },
  };
}
