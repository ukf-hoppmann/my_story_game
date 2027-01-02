import { swipeStep } from "../src/screens/Play/swipe";

test.each([
  [-80, 5, -1],
  [80, -5, 1],
  [-20, 0, 0],
  [-80, 90, 0],
])("a move of %i/%i steps %i", (dx, dy, step) => {
  expect(swipeStep(dx, dy)).toBe(step);
});
