// Like a chat: the feed stays at its newest end while the reader is there, and
// stays put once they scrolled up.
import { useLayoutEffect, useRef, type MutableRefObject } from "react";

const END_PX = 24;

/** Where the reader is; null: at the newest end. The frame of the game keeps
 *  it, so it outlives a visit to another page. */
export type ReadingPosition = MutableRefObject<number | null>;

export function useStickToEnd(positionRef: ReadingPosition) {
  const feedRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);

  function toEnd() {
    const feed = feedRef.current;
    if (feed) feed.scrollTop = feed.scrollHeight;
  }

  useLayoutEffect(() => {
    const feed = feedRef.current;
    if (feed && positionRef.current !== null) feed.scrollTop = positionRef.current;
    // Pictures, a growing field and the keyboard change the height later.
    if (typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() => {
      if (positionRef.current === null) toEnd();
    });
    if (feed) observer.observe(feed);
    if (contentRef.current) observer.observe(contentRef.current);
    return () => observer.disconnect();
  }, [positionRef]);

  // New text, before it is painted.
  useLayoutEffect(() => {
    if (positionRef.current === null) toEnd();
  });

  return {
    feedRef,
    contentRef,
    onScroll() {
      const feed = feedRef.current;
      if (!feed) return;
      const atEnd = feed.scrollHeight - feed.scrollTop - feed.clientHeight < END_PX;
      positionRef.current = atEnd ? null : feed.scrollTop;
    },
    /** Back to the newest end, e.g. when the reader sends something. */
    stick() {
      positionRef.current = null;
      toEnd();
    },
  };
}
