import { clearDrafts, readDraft, writeDraft } from "../src/ui/drafts";

beforeEach(() => localStorage.clear());

test("one unsent text per game, gone when cleared", () => {
  writeDraft("a", "Ich gehe.");
  writeDraft("b", "Ich warte.");
  writeDraft("a", "Ich gehe los.");

  expect(readDraft("a")).toBe("Ich gehe los.");
  expect(readDraft("b")).toBe("Ich warte.");

  writeDraft("b", "");
  expect(readDraft("b")).toBe("");

  clearDrafts();
  expect(readDraft("a")).toBe("");
});

test("a broken store counts as empty", () => {
  localStorage.setItem("storygame.drafts", "nonsense");

  expect(readDraft("a")).toBe("");
  writeDraft("a", "x");
  expect(readDraft("a")).toBe("x");
});
