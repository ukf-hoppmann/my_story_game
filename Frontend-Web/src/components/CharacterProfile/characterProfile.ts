import type { TFunction } from "i18next";
import type { CharacterProfile, Gender } from "../../api/types";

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

/** The choices for the gender in display order; empty means not known. */
export const GENDERS = ["male", "female", "diverse"] as const satisfies readonly Gender[];

/** The backend's limits for texts the user writes. */
export const PROFILE_FIELD_MAX_LENGTH = 300;
export const CHARACTER_DESCRIPTION_MAX_LENGTH = 2000;
export const CHARACTER_NAME_MAX_LENGTH = 100;

export const EMPTY_PROFILE: CharacterProfile = {
  age: "",
  gender: "",
  appearance: "",
  background: "",
  traits: "",
  abilities: "",
};

/** Only the six fields, whatever else a stored profile carries. */
export function profileTexts(profile: CharacterProfile | null | undefined): CharacterProfile {
  const source = profile ?? EMPTY_PROFILE;
  return Object.fromEntries(PROFILE_FIELDS.map((field) => [field, source[field]])) as unknown as CharacterProfile;
}

export function hasProfileText(profile: CharacterProfile): boolean {
  return PROFILE_FIELDS.some((field) => profile[field].trim().length > 0);
}

/** A field as the user reads it; empty when nothing is known. */
export function profileFieldText(t: TFunction, profile: CharacterProfile, field: ProfileField): string {
  if (field === "gender") {
    return profile.gender && t(`characterProfile.genders.${profile.gender}`);
  }
  return profile[field];
}
