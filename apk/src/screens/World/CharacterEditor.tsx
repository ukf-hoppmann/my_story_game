// Changing one figure, over the whole screen: only this page's own ways lead
// out, so nothing typed is lost without asking.
import { useEffect, useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import type { WorldEntity } from "@web/api/types";
import {
  CHARACTER_DESCRIPTION_MAX_LENGTH,
  CHARACTER_NAME_MAX_LENGTH,
} from "@web/components/CharacterProfile/characterProfile";
import { ProfileFields } from "@web/components/CharacterProfile/ProfileFields";
import { ErrorBanner } from "@web/components/ErrorBanner/ErrorBanner";
import { CHARACTER_SAVE_ERROR_KEYS } from "@web/features/world/refusalKeys";
import { useCharacterEditor, type CharacterEditing } from "@web/features/world/useCharacterEditor";
import { useBackHandler } from "../../ui/back";
import { ConfirmSheet } from "../../ui/Sheet";
import { TopBar } from "../../ui/TopBar";

export function CharacterEditor({
  entity,
  editing,
  onClose,
}: {
  entity: WorldEntity;
  editing: CharacterEditing;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const id = useId();
  const [asking, setAsking] = useState(false);
  const { name, aliases, description, profile, changed, canSave, saveError, setName, setField, save } = useCharacterEditor({
    entity,
    editing,
    onSaved: onClose,
  });
  const leave = () => (changed ? setAsking(true) : onClose());
  useBackHandler(leave);

  // The refusal stands below the fields, maybe out of sight.
  const refusal = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (saveError) refusal.current?.scrollIntoView?.({ block: "nearest" });
  }, [saveError]);

  return (
    <div className="world-editor" role="dialog" aria-modal="true" aria-label={t("characterProfile.edit")}>
      <TopBar title={t("characterProfile.edit")} subtitle={entity.label} />
      <div className="page world-editor-fields">
        <div className="profile-field">
          <label htmlFor={`${id}-name`}>{t("characterProfile.name")}</label>
          <input id={`${id}-name`} value={name} maxLength={CHARACTER_NAME_MAX_LENGTH} onChange={(event) => setName(event.target.value)} />
        </div>
        <div className="profile-field">
          <label htmlFor={`${id}-aliases`}>{t("characterProfile.aliases")}</label>
          <textarea
            id={`${id}-aliases`}
            value={aliases}
            rows={Math.max(2, aliases.split("\n").length)}
            onChange={(event) => setField("aliases", event.target.value)}
          />
        </div>
        <div className="profile-field">
          <label htmlFor={`${id}-description`}>{t("characterProfile.description")}</label>
          <textarea
            id={`${id}-description`}
            rows={4}
            value={description}
            maxLength={CHARACTER_DESCRIPTION_MAX_LENGTH}
            onChange={(event) => setField("description", event.target.value)}
          />
        </div>
        <ProfileFields value={profile} onChange={setField} />
        {Boolean(saveError) && (
          <div role="alert" ref={refusal}>
            <ErrorBanner error={saveError} knownCodes={CHARACTER_SAVE_ERROR_KEYS} fallbackKey="characterProfile.errors.save" />
          </div>
        )}
      </div>
      <footer>
        <p role="status">{editing.turnRunning ? t("characterProfile.turnRunning") : t("characterProfile.hint")}</p>
        <div>
          <button type="button" className="app-button" onClick={leave}>
            {t("common.cancel")}
          </button>
          <button type="button" className="app-button app-button--gold" disabled={!canSave} onClick={save}>
            {t("characterProfile.save")}
          </button>
        </div>
      </footer>
      {asking && (
        <ConfirmSheet
          title={t("app.world.discardTitle")}
          message={t("app.world.discardHint")}
          confirmLabel={t("play.settings.discard")}
          onConfirm={onClose}
          onClose={() => setAsking(false)}
        />
      )}
    </div>
  );
}
