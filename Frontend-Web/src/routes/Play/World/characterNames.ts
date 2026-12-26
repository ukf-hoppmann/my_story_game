/** The further names of a character as the editor holds them: one per line. */

/** What the field shows as long as the user has not typed into it. The former
 *  name is suggested as a further one, so that the story still recognises the
 *  character by it; the user can take it out. */
export function suggestedAliasText(formerLabel: string, aliases: string[], renamed: boolean): string {
  return [...(renamed ? [formerLabel] : []), ...aliases].join("\n");
}

/** The suggestion for a name changed after the user had typed further names. */
export function withFormerName(formerLabel: string, aliasText: string): string {
  return `${formerLabel}\n${aliasText}`;
}

/** The names of the field, without blank lines. */
export function aliasLines(aliasText: string): string[] {
  return aliasText.split("\n").map((line) => line.trim()).filter(Boolean);
}
