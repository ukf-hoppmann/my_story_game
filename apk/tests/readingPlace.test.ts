// Where a reader is in the story, as a turn rather than as pixels: a change of
// width wraps every line anew.
import { placeAt, scrollTopFor, type Box } from "../src/screens/Play/readingPlace";

const boxes: Box[] = [
  { turn: "1", top: 0, height: 400 },
  { turn: "2", top: 400, height: 200 },
  { turn: "3", top: 600, height: 600 },
];

test("the place is the turn at the upper edge and how far it is read", () => {
  expect(placeAt(boxes, 450, 390)).toEqual({ turn: "2", offset: 50, height: 200, width: 390 });
  expect(placeAt([], 450, 390)).toBeNull();
});

test("at another width the same part of the turn is at the upper edge", () => {
  const place = placeAt(boxes, 900, 390)!;

  expect(scrollTopFor(place, { turn: "3", top: 300, height: 300 }, 800)).toBe(450);
});

test("at the same width the text stays where it was when something below it grows", () => {
  const place = placeAt(boxes, 450, 390)!;

  expect(scrollTopFor(place, { turn: "2", top: 700, height: 500 }, 390)).toBe(750);
});
