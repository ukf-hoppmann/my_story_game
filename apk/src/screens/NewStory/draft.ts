import type { PromptProfileCatalog } from "@web/api/types";
import type { WizardState, WizardTextField } from "@web/features/wizard/wizardSlice";
import { hasProfileText } from "@web/components/CharacterProfile/characterProfile";

const CHOICES: [string, WizardTextField][] = [
  ["genre", "genre"],
  ["content_profile", "contentProfile"],
  ["perspective", "perspective"],
  ["player_agency", "playerAgency"],
  ["prose_style", "proseStyle"],
  ["pacing", "pacing"],
  ["length", "length"],
  ["consequence", "consequence"],
  ["challenge", "challenge"],
];

/** Whether the user put something into the draft that leaving could lose: a
 *  text, a proposal, or a choice other than the catalog's default. */
export function isDraftStarted(wizard: WizardState, catalog: PromptProfileCatalog | undefined): boolean {
  const typed =
    Boolean(wizard.proposal) ||
    wizard.premise.trim() !== "" ||
    wizard.characters.length > 1 ||
    wizard.characters.some((c) => c.name.trim() || c.description.trim() || hasProfileText(c.profile));
  if (typed || wizard.tone !== "" || wizard.controlMode !== "player" || !wizard.questsEnabled) return true;
  return CHOICES.some(([id, field]) => {
    const category = catalog?.categories.find((candidate) => candidate.id === id);
    return Boolean(category) && wizard[field] !== "" && wizard[field] !== category!.default_option_id;
  });
}
