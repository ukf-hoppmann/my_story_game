import { playedAt } from "../src/screens/Library/playedAt";

const now = new Date(2027, 0, 2, 18, 0);

test.each([
  [new Date(2027, 0, 2, 16, 20), "heute, 16:20"],
  [new Date(2027, 0, 1, 9, 5), "gestern, 09:05"],
  [new Date(2027, 0, 1, 0, 0), "gestern, 00:00"],
  [new Date(2026, 11, 29, 12, 0), "29. Dezember 2026"],
])("%s reads as %s", (date, text) => {
  expect(playedAt(date.toISOString(), now)).toBe(text);
});

test("the year is left out within the current one", () => {
  expect(playedAt(new Date(2027, 0, 2, 12).toISOString(), new Date(2027, 5, 1))).toBe("2. Januar");
});
