import { layoutFor } from "../src/ui/layout";

test("below 600 it is the phone", () => {
  expect(layoutFor(390, 844)).toBe("compact");
  expect(layoutFor(599, 900)).toBe("compact");
});

test("from 600 the bar stands at the left", () => {
  expect(layoutFor(600, 960)).toBe("rail");
  expect(layoutFor(839, 1280)).toBe("rail");
});

test("from 840 there are two columns", () => {
  expect(layoutFor(840, 480)).toBe("split");
  expect(layoutFor(1280, 800)).toBe("split");
});

test("a phone on its side keeps one column", () => {
  expect(layoutFor(844, 390)).toBe("rail");
  expect(layoutFor(900, 479)).toBe("rail");
});
