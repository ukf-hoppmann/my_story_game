import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import { useEditCharacterMutation } from "../../../api/apiSlice";
import type { CharacterProfile, WorldEntity } from "../../../api/types";
import { Button } from "../../../components/Button/Button";
import {
  CHARACTER_DESCRIPTION_MAX_LENGTH,
  PROFILE_FIELDS,
  profileFieldText,
  profileTexts,
} from "../../../components/CharacterProfile/characterProfile";
import { ProfileFields } from "../../../components/CharacterProfile/ProfileFields";
import { ErrorBanner } from "../../../components/ErrorBanner/ErrorBanner";
import { SectionHeading } from "./WorldParts";

/** What editing a character needs from the screen; without it the view is read-only. */
export interface CharacterEditing {
  runId: string;
  revision: number;
  turnRunning: boolean;
  onConflict: () => void;
}

const SAVE_ERROR_KEYS: Record<string, string> = {
  revision_conflict: "characterProfile.errors.revisionConflict",
  turn_in_progress: "characterProfile.errors.turnInProgress",
};

/** Description and profile of one character, changeable by the user at any
 *  time except while a turn is narrated. */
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

type Draft = Partial<CharacterProfile & { description: string }>;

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
  const descriptionId = useId();
  const [editCharacter, editState] = useEditCharacterMutation();
  // Only what the user touched: a turn that ends meanwhile may have filled
  // another field, and saving must not empty it again.
  const [draft, setDraft] = useState<Draft>({});
  const { description, ...profile } = { description: entity.description, ...profileTexts(entity.profile), ...draft };
  const changed = Object.keys(draft).length > 0;

  async function handleSave() {
    const result = await editCharacter({
      runId: editing.runId,
      entityId: entity.id,
      payload: { base_revision: editing.revision, description, profile },
    });
    if ("error" in result) {
      editing.onConflict();
    } else {
      onClose();
    }
  }

  return (
    <section className="world-profile-editor">
      <SectionHeading>{t("characterProfile.title")}</SectionHeading>
      <div className="profile-field">
        <label htmlFor={descriptionId}>{t("characterProfile.description")}</label>
        <textarea
          id={descriptionId}
          value={description}
          maxLength={CHARACTER_DESCRIPTION_MAX_LENGTH}
          onChange={(event) => setDraft({ ...draft, description: event.target.value })}
        />
      </div>
      <ProfileFields value={profile} onChange={(field, value) => setDraft({ ...draft, [field]: value })} />
      {Boolean(editState.error) && (
        <div role="alert">
          <ErrorBanner error={editState.error} knownCodes={SAVE_ERROR_KEYS} fallbackKey="characterProfile.errors.save" />
        </div>
      )}
      <div className="world-profile-actions">
        <span role="status">{editing.turnRunning ? t("characterProfile.turnRunning") : t("characterProfile.hint")}</span>
        <Button variant="ghost" onClick={onClose}>
          {t("common.cancel")}
        </Button>
        <Button disabled={!changed || editing.turnRunning || editState.isLoading} onClick={handleSave}>
          {t("characterProfile.save")}
        </Button>
      </div>
    </section>
  );
}
