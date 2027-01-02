/** One turn's box in the feed, measured from the top of the content. */
export interface Box {
  turn: string;
  top: number;
  height: number;
}

/** Where the reader is: this far into that turn, as measured at that width. */
export interface ReadingPlace {
  turn: string;
  offset: number;
  height: number;
  width: number;
}

/** The place of a feed scrolled to `scrollTop`: the first turn that reaches
 *  below the upper edge. */
export function placeAt(boxes: Box[], scrollTop: number, width: number): ReadingPlace | null {
  const box = boxes.find((candidate) => candidate.top + candidate.height > scrollTop);
  return box ? { turn: box.turn, offset: scrollTop - box.top, height: box.height, width } : null;
}

/** Where to scroll so that the place is at the upper edge again. At another
 *  width the turn's lines wrap anew, so the same part of it counts. */
export function scrollTopFor(place: ReadingPlace, box: Box, width: number): number {
  const share = width === place.width || place.height === 0 ? 1 : box.height / place.height;
  return box.top + place.offset * share;
}
