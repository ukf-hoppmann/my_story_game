import type { PromptProfileCatalog } from "@web/api/types";
import wizardReducer, {
  characterAdded,
  characterFieldChanged,
  characterProfileChanged,
  controlModeChanged,
  fieldChanged,
  questsToggled,
} from "@web/features/wizard/wizardSlice";
import { isDraftStarted } from "../src/screens/NewStory/draft";
import { genreImage } from "../src/screens/NewStory/genreImage";

const catalog: PromptProfileCatalog = {
  package_id: "p",
  package_version: "1",
  categories: [
    { id: "genre", default_option_id: "fantasy", options: [] },
    { id: "tone", default_option_id: "balanced", options: [] },
  ],
};
const empty = wizardReducer(undefined, { type: "start" });
const after = (...actions: Parameters<typeof wizardReducer>[1][]) => actions.reduce(wizardReducer, empty);

test("an untouched draft, also with the catalog's defaults, is not started", () => {
  expect(isDraftStarted(empty, catalog)).toBe(false);
  expect(isDraftStarted(after(fieldChanged({ field: "genre", value: "fantasy" })), catalog)).toBe(false);
  expect(isDraftStarted(after(fieldChanged({ field: "premise", value: "   " })), catalog)).toBe(false);
});

test.each([
  ["a premise", fieldChanged({ field: "premise", value: "Ein Schiff." })],
  ["another genre", fieldChanged({ field: "genre", value: "romance" })],
  ["a tone", fieldChanged({ field: "tone", value: "balanced" })],
  ["the director mode", controlModeChanged("director")],
  ["no quests", questsToggled(false)],
  ["a name", characterFieldChanged({ index: 0, field: "name", value: "Panjo" })],
  ["a profile", characterProfileChanged({ index: 0, field: "age", value: "30" })],
  ["a second character", characterAdded()],
])("%s starts the draft", (_name, action) => {
  expect(isDraftStarted(after(action), catalog)).toBe(true);
});

test("a genre has its own image inside the app, an unknown one none", () => {
  expect(genreImage("science_fiction")).toMatch(/science_fiction/);
  expect(genreImage("western")).toBeUndefined();
  expect(genreImage("constructor")).toBeUndefined();
});
