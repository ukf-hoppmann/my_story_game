import { useId } from "react";
import { useTranslation } from "react-i18next";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import type { WorldEntity } from "../../api/types";
import {
  CHARACTER_DESCRIPTION_MAX_LENGTH,
  PROFILE_FIELDS,
  profileFieldText,
  profileTexts,
} from "../../components/CharacterProfile/characterProfile";
import { ProfileFields } from "../../components/CharacterProfile/ProfileFields";
import { characterDescriptionEdited, characterProfileEdited } from "../../features/wizard/wizardSlice";
import { Disclosure } from "./Disclosure";

/** What the proposal says about a character, as one line, and the inputs to
 *  change it before the story starts. */
export function ProposedCharacterTexts({ entity }: { entity: WorldEntity }) {
  const { t } = useTranslation();
  const dispatch = useAppDispatch();
  const descriptionId = useId();
  const decision = useAppSelector((state) => state.wizard.characterDecisions[entity.id]);
  const description = decision?.description ?? entity.description;
  const profile = decision?.profile ?? profileTexts(entity.profile);
  const known = [description, ...PROFILE_FIELDS.map((field) => profileFieldText(t, profile, field))].filter((text) =>
    text.trim(),
  );

  return (
    <div className="wizard-character-texts">
      <p className="wizard-hint">{known.join(" · ") || t("characterProfile.empty")}</p>
      <Disclosure label={t("wizard.characterTexts", { name: entity.label })}>
        <div className="wizard-character-draft">
          <div className="profile-field">
            <label htmlFor={descriptionId}>{t("characterProfile.description")}</label>
            <textarea
              id={descriptionId}
              value={description}
              maxLength={CHARACTER_DESCRIPTION_MAX_LENGTH}
              onChange={(event) =>
                dispatch(characterDescriptionEdited({ entityId: entity.id, value: event.target.value }))
              }
            />
          </div>
          <ProfileFields
            value={profile}
            onChange={(field, value) => dispatch(characterProfileEdited({ entityId: entity.id, field, value }))}
          />
          <p className="wizard-hint">{t("characterProfile.hint")}</p>
        </div>
      </Disclosure>
    </div>
  );
}
