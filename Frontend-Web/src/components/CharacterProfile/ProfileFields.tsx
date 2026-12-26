import { useId } from "react";
import { useTranslation } from "react-i18next";
import type { CharacterProfile } from "../../api/types";
import { GENDERS, PROFILE_FIELD_MAX_LENGTH, PROFILE_FIELDS, type ProfileField } from "./characterProfile";
import "./ProfileFields.css";

const SHORT_FIELDS: ReadonlySet<ProfileField> = new Set(["age", "gender"]);

export interface ProfileFieldsProps {
  value: CharacterProfile;
  onChange: (field: ProfileField, value: string) => void;
  disabled?: boolean;
}

/** The six optional inputs of a character profile, used by the wizard and
 *  the world view. */
export function ProfileFields({ value, onChange, disabled }: ProfileFieldsProps) {
  const { t } = useTranslation();
  const idPrefix = useId();

  return (
    <div className="profile-fields">
      {PROFILE_FIELDS.map((field) => {
        const id = `${idPrefix}-${field}`;
        const Input = SHORT_FIELDS.has(field) ? "input" : "textarea";
        return (
          <div className={SHORT_FIELDS.has(field) ? "profile-field profile-field--short" : "profile-field"} key={field}>
            <label htmlFor={id}>{t(`characterProfile.fields.${field}`)}</label>
            {field === "gender" ? (
              <select
                id={id}
                value={value.gender}
                disabled={disabled}
                onChange={(event) => onChange(field, event.target.value)}
              >
                <option value="">{t("characterProfile.genders.unknown")}</option>
                {GENDERS.map((gender) => (
                  <option key={gender} value={gender}>
                    {t(`characterProfile.genders.${gender}`)}
                  </option>
                ))}
              </select>
            ) : (
              <Input
                id={id}
                value={value[field]}
                maxLength={PROFILE_FIELD_MAX_LENGTH}
                disabled={disabled}
                placeholder={t(`characterProfile.placeholders.${field}`)}
                onChange={(event) => onChange(field, event.target.value)}
              />
            )}
          </div>
        );
      })}
    </div>
  );
}
