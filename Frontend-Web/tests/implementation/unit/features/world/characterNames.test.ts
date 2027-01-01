import { describe, expect, it } from "vitest";
import { aliasLines, suggestedAliasText, withFormerName } from "../../../../../src/features/world/characterNames";

describe("further names of a character", () => {
  it("suggests the former name first once the character is renamed", () => {
    expect(suggestedAliasText("hagere Frau", ["Botin"], true)).toBe("hagere Frau\nBotin");
    expect(suggestedAliasText("hagere Frau", ["Botin"], false)).toBe("Botin");
  });

  it("puts the former name before what the user typed", () => {
    expect(withFormerName("hagere Frau", "Läuferin")).toBe("hagere Frau\nLäuferin");
  });

  it("reads one name per line without blanks", () => {
    expect(aliasLines(" Botin \n\nLäuferin\n")).toEqual(["Botin", "Läuferin"]);
  });
});
