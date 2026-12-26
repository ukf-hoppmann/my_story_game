import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import { useEditCharacterMutation } from "../../../api/apiSlice";
import type { CharacterProfile, WorldEntity } from "../../../api/types";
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

type Draft = Partial<CharacterProfile & { description: string; name: string; aliases: string }>;

const lines = (text: string) => text.split("\n").map((line) => line.trim()).filter(Boolean);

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
  const [editCharacter, editState] = useEditCharacterMutation();
  // Only what the user touched: a turn that ends meanwhile may have filled
  // another field, and saving must not empty it again.
  const [draft, setDraft] = useState<Draft>({});
  const { name: draftName, aliases: draftAliases, ...texts } = draft;
  const { description, ...profile } = { description: entity.description, ...profileTexts(entity.profile), ...texts };
  const name = draftName ?? entity.label;
  const renamed = draftName !== undefined && name.trim() !== entity.label;
  // The former name is suggested as a further one, so that the story still
  // recognises the character by it; the user can take it out.
  const aliases = draftAliases ?? [...(renamed ? [entity.label] : []), ...entity.aliases].join("\n");
  const changed = Object.keys(draft).length > 0;

  function handleName(value: string) {
    const aliasesCameFirst = draftName === undefined && draftAliases !== undefined;
    setDraft({
      ...draft,
      name: value,
      ...(aliasesCameFirst && { aliases: `${entity.label}\n${draftAliases}` }),
    });
  }

  async function handleSave() {
    const result = await editCharacter({
      runId: editing.runId,
      entityId: entity.id,
      payload: {
        base_revision: editing.revision,
        ...(renamed && { name: name.trim() }),
        ...((renamed || draftAliases !== undefined) && { aliases: lines(aliases) }),
        description,
        profile,
      },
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
        <label htmlFor={`${idPrefix}-name`}>{t("characterProfile.name")}</label>
        <input
          id={`${idPrefix}-name`}
          value={name}
          maxLength={CHARACTER_NAME_MAX_LENGTH}
          onChange={(event) => handleName(event.target.value)}
        />
      </div>
      <div className="profile-field">
        <label htmlFor={`${idPrefix}-aliases`}>{t("characterProfile.aliases")}</label>
        <textarea
          id={`${idPrefix}-aliases`}
          value={aliases}
          rows={Math.max(2, aliases.split("\n").length)}
          onChange={(event) => setDraft({ ...draft, aliases: event.target.value })}
        />
      </div>
      <div className="profile-field">
        <label htmlFor={`${idPrefix}-description`}>{t("characterProfile.description")}</label>
        <textarea
          id={`${idPrefix}-description`}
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
        <Button disabled={!changed || !name.trim() || editing.turnRunning || editState.isLoading} onClick={handleSave}>
          {t("characterProfile.save")}
        </Button>
      </div>
    </section>
  );
}
