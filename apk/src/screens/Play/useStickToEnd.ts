// Like a chat: the feed stays at its newest end while the reader is there, and
// stays with the text they read once they scrolled up.
import { useLayoutEffect, useRef, type MutableRefObject } from "react";
import { placeAt, scrollTopFor, type Box, type ReadingPlace } from "./readingPlace";

const END_PX = 24;

/** Where the reader is; null: at the newest end. The frame of the game keeps
 *  it, so it outlives a visit to another page. */
export type ReadingPosition = MutableRefObject<ReadingPlace | null>;

function boxesOf(feed: HTMLElement): Box[] {
  const origin = feed.getBoundingClientRect().top - feed.scrollTop;
  return Array.from(feed.querySelectorAll<HTMLElement>("[data-turn]"), (element) => {
    const { top, height } = element.getBoundingClientRect();
    return { turn: element.dataset.turn!, top: top - origin, height };
  });
}

export function useStickToEnd(positionRef: ReadingPosition) {
  const feedRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  // The sizes the feed had when it was last scrolled or placed.
  const laidOutRef = useRef("");
  const sizes = (feed: HTMLElement) => `${feed.clientWidth}x${feed.clientHeight}x${feed.scrollHeight}`;

  function toEnd() {
    const feed = feedRef.current;
    if (!feed) return;
    feed.scrollTop = feed.scrollHeight;
    laidOutRef.current = sizes(feed);
  }

  /** Brings the reader's place back after something moved it. */
  function settle() {
    const feed = feedRef.current;
    if (!feed) return;
    laidOutRef.current = sizes(feed);
    const place = positionRef.current;
    if (!place) {
      toEnd();
      return;
    }
    const box = boxesOf(feed).find((candidate) => candidate.turn === place.turn);
    if (box) feed.scrollTop = scrollTopFor(place, box, feed.clientWidth);
  }

  useLayoutEffect(() => {
    const feed = feedRef.current;
    settle();
    // Pictures, a growing field, the keyboard and another width change the
    // height later.
    if (typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(settle);
    if (feed) observer.observe(feed);
    if (contentRef.current) observer.observe(contentRef.current);
    return () => observer.disconnect();
    // `settle` reads only refs.
    // eslint-disable-next-line react-hooks/exhaustive-deps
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
      // A scroll that comes with another size says nothing about the reader:
      // the size is handled first, and the place kept.
      if (!feed || sizes(feed) !== laidOutRef.current) return;
      const atEnd = feed.scrollHeight - feed.scrollTop - feed.clientHeight < END_PX;
      positionRef.current = atEnd ? null : placeAt(boxesOf(feed), feed.scrollTop, feed.clientWidth);
    },
    /** Back to the newest end, e.g. when the reader sends something. */
    stick() {
      positionRef.current = null;
      toEnd();
    },
  };
}
