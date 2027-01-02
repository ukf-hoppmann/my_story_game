import { useLayoutEffect, useRef, useState } from "react";

/** The scrolling story feed. Like a chat it lands on its end whenever
 *  `resetKey` changes (load, new turn, switch of view or tab), and it tells
 *  which turn (`data-turn`) is at the top. */
export function useReadingWindow(resetKey: string) {
  const feedRef = useRef<HTMLDivElement>(null);
  // The story turn at the top of the feed; undefined while the feed sits at
  // its end, where the newest picture belongs.
  const [visibleTurn, setVisibleTurn] = useState<number | undefined>(undefined);
  const [seenKey, setSeenKey] = useState(resetKey);
  if (seenKey !== resetKey) {
    setSeenKey(resetKey);
    setVisibleTurn(undefined);
  }

  useLayoutEffect(() => {
    const feed = feedRef.current;
    if (feed) {
      feed.scrollTop = feed.scrollHeight;
    }
  }, [resetKey]);

  function onScroll() {
    const feed = feedRef.current;
    if (!feed) {
      return;
    }
    if (feed.scrollTop + feed.clientHeight >= feed.scrollHeight - 4) {
      setVisibleTurn(undefined);
      return;
    }
    const lineY = feed.getBoundingClientRect().top + 40;
    let current = 0;
    for (const element of feed.querySelectorAll<HTMLElement>("[data-turn]")) {
      if (element.getBoundingClientRect().top > lineY) {
        break;
      }
      current = Number(element.dataset.turn);
    }
    setVisibleTurn(current);
  }

  return { feedRef, visibleTurn, onScroll };
}
