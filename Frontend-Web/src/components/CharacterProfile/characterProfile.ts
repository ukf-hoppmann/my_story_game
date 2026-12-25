import type { CharacterProfile } from "../../api/types";

/** The fields of a character profile in display order. */
export const PROFILE_FIELDS = [
  "age",
  "gender",
  "appearance",
  "background",
  "traits",
  "abilities",
] as const satisfies readonly (keyof CharacterProfile)[];

export type ProfileField = (typeof PROFILE_FIELDS)[number];

/** The backend's limits for texts the user writes. */
export const PROFILE_FIELD_MAX_LENGTH = 300;
export const CHARACTER_DESCRIPTION_MAX_LENGTH = 2000;

export const EMPTY_PROFILE: CharacterProfile = {
  age: "",
  gender: "",
  appearance: "",
  background: "",
  traits: "",
  abilities: "",
};

/** Only the six text fields, whatever else a stored profile carries. */
export function profileTexts(profile: CharacterProfile | null | undefined): CharacterProfile {
  const source = profile ?? EMPTY_PROFILE;
  return Object.fromEntries(PROFILE_FIELDS.map((field) => [field, source[field]])) as unknown as CharacterProfile;
}

export function hasProfileText(profile: CharacterProfile): boolean {
  return PROFILE_FIELDS.some((field) => profile[field].trim().length > 0);
}
