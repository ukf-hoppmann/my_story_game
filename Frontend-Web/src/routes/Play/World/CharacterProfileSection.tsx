import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import type { WorldEntity } from "../../../api/types";
import { Button } from "../../../components/Button/Button";
import {
  CHARACTER_DESCRIPTION_MAX_LENGTH,
  CHARACTER_NAME_MAX_LENGTH,
  PROFILE_FIELDS,
  profileFieldText,
  profileTexts,
} from "../../../components/CharacterProfile/characterProfile";
import { ProfileFields } from "../../../components/CharacterProfile/ProfileFields";
import { ErrorBanner } from "../../../components/ErrorBanner/ErrorBanner";
import { useCharacterEditor, type CharacterEditing } from "../../../features/world/useCharacterEditor";
import { SectionHeading } from "./WorldParts";

export type { CharacterEditing };

const SAVE_ERROR_KEYS: Record<string, string> = {
  revision_conflict: "characterProfile.errors.revisionConflict",
  turn_in_progress: "characterProfile.errors.turnInProgress",
};

/** Description and profile of one character. The user can change them, the
 *  name and the aliases at any time except while a turn is narrated. */
export function CharacterProfileSection({ entity, editing }: { entity: WorldEntity; editing?: CharacterEditing }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const profile = profileTexts(entity.profile);
  const filled = PROFILE_FIELDS.filter((field) => profile[field]);

  if (open && editing) {
    return <CharacterEditor entity={entity} editing={editing} onClose={() => setOpen(false)} />;
  }
  return (
    <>
      {entity.description && <p className="world-desc">{entity.description}</p>}
      <section>
        <SectionHeading>{t("characterProfile.title")}</SectionHeading>
        {filled.length === 0 ? (
          <p className="world-empty">{t("characterProfile.empty")}</p>
        ) : (
          <dl className="world-profile">
            {filled.map((field) => (
              <div key={field}>
                <dt>{t(`characterProfile.fields.${field}`)}</dt>
                <dd>{profileFieldText(t, profile, field)}</dd>
              </div>
            ))}
          </dl>
        )}
        {editing && (
          <Button variant="ghost" className="world-profile-edit" onClick={() => setOpen(true)}>
            {t("characterProfile.edit")}
          </Button>
        )}
      </section>
    </>
  );
}

function CharacterEditor({
  entity,
  editing,
  onClose,
}: {
  entity: WorldEntity;
  editing: CharacterEditing;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const idPrefix = useId();
  const { name, aliases, description, profile, canSave, saveError, setName, setField, save } = useCharacterEditor({
    entity,
    editing,
    onSaved: onClose,
  });

  return (
    <section className="world-profile-editor">
      <SectionHeading>{t("characterProfile.title")}</SectionHeading>
      <div className="profile-field">
        <label htmlFor={`${idPrefix}-name`}>{t("characterProfile.name")}</label>
        <input
          id={`${idPrefix}-name`}
          value={name}
          maxLength={CHARACTER_NAME_MAX_LENGTH}
          onChange={(event) => setName(event.target.value)}
        />
      </div>
      <div className="profile-field">
        <label htmlFor={`${idPrefix}-aliases`}>{t("characterProfile.aliases")}</label>
        <textarea
          id={`${idPrefix}-aliases`}
          value={aliases}
          rows={Math.max(2, aliases.split("\n").length)}
          onChange={(event) => setField("aliases", event.target.value)}
        />
      </div>
      <div className="profile-field">
        <label htmlFor={`${idPrefix}-description`}>{t("characterProfile.description")}</label>
        <textarea
          id={`${idPrefix}-description`}
          value={description}
          maxLength={CHARACTER_DESCRIPTION_MAX_LENGTH}
          onChange={(event) => setField("description", event.target.value)}
        />
      </div>
      <ProfileFields value={profile} onChange={setField} />
      {Boolean(saveError) && (
        <div role="alert">
          <ErrorBanner error={saveError} knownCodes={SAVE_ERROR_KEYS} fallbackKey="characterProfile.errors.save" />
        </div>
      )}
      <div className="world-profile-actions">
        <span role="status">{editing.turnRunning ? t("characterProfile.turnRunning") : t("characterProfile.hint")}</span>
        <Button variant="ghost" onClick={onClose}>
          {t("common.cancel")}
        </Button>
        <Button disabled={!canSave} onClick={save}>
          {t("characterProfile.save")}
        </Button>
      </div>
    </section>
  );
}
