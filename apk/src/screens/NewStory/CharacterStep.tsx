import { useTranslation } from "react-i18next";
import type { PromptProfileCatalog } from "@web/api/types";
import {
  CHARACTER_DESCRIPTION_MAX_LENGTH,
  CHARACTER_NAME_MAX_LENGTH,
  hasProfileText,
} from "@web/components/CharacterProfile/characterProfile";
import { useWizardDispatch, useWizardSelector } from "@web/features/wizard/hooks";
import {
  characterAdded,
  characterFieldChanged,
  characterRemoved,
  controlModeChanged,
  fieldChanged,
} from "@web/features/wizard/wizardSlice";
import { PlusIcon } from "@web/icons";
import { CategoryRow, Row } from "./parts";

const PREMISE_MAX_LENGTH = 500;

export function CharacterStep({ catalog, onOpenProfile }: { catalog: PromptProfileCatalog; onOpenProfile: () => void }) {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const wizard = useWizardSelector((state) => state.wizard);
  const player = wizard.controlMode === "player";
  const characters = player ? wizard.characters.slice(0, 1) : wizard.characters;

  return (
    <>
      <div className="new-field">
        <label htmlFor="new-premise">{t("wizard.labels.premise")}</label>
        <textarea
          id="new-premise"
          rows={4}
          placeholder={t("wizard.premisePlaceholder")}
          maxLength={PREMISE_MAX_LENGTH}
          value={wizard.premise}
          onChange={(event) => dispatch(fieldChanged({ field: "premise", value: event.target.value }))}
        />
        <span className="new-count">
          {wizard.premise.length} / {PREMISE_MAX_LENGTH}
        </span>
      </div>

      <section>
        <h2 className="new-heading" id="new-viewpoint">
          {t("wizard.labels.viewpoint")}
        </h2>
        <div className="new-modes" role="group" aria-labelledby="new-viewpoint">
          <button type="button" aria-pressed={player} onClick={() => dispatch(controlModeChanged("player"))}>
            {t("wizard.controlModePlayer")}
          </button>
          <button type="button" aria-pressed={!player} onClick={() => dispatch(controlModeChanged("director"))}>
            {t("wizard.controlModeDirector")}
          </button>
        </div>
        <p className="new-hint">{t(player ? "wizard.playerModeHint" : "wizard.directorModeHint")}</p>
      </section>

      {characters.map((character, index) => (
        <div className={player ? "new-group" : "new-card"} key={index}>
          {!player && (
            <div className="new-card-head">
              <h2 className="new-heading">{t("wizard.characterHeading", { number: index + 1 })}</h2>
              {characters.length > 1 && (
                <button type="button" className="new-link" onClick={() => dispatch(characterRemoved(index))}>
                  {t("common.remove")}
                </button>
              )}
            </div>
          )}
          <div className="new-field">
            <label htmlFor={`new-name-${index}`}>{t("wizard.labels.name")}</label>
            <input
              id={`new-name-${index}`}
              type="text"
              placeholder={t("wizard.namePlaceholderOptional")}
              maxLength={CHARACTER_NAME_MAX_LENGTH}
              value={character.name}
              onChange={(event) => dispatch(characterFieldChanged({ index, field: "name", value: event.target.value }))}
            />
          </div>
          <div className="new-field">
            <label htmlFor={`new-description-${index}`}>{t("wizard.labels.whoAreYou")}</label>
            <textarea
              id={`new-description-${index}`}
              rows={2}
              placeholder={t("wizard.descriptionPlaceholder")}
              maxLength={CHARACTER_DESCRIPTION_MAX_LENGTH}
              value={character.description}
              onChange={(event) =>
                dispatch(characterFieldChanged({ index, field: "description", value: event.target.value }))
              }
            />
          </div>
        </div>
      ))}

      {!player && (
        <button type="button" className="app-button new-add" onClick={() => dispatch(characterAdded())}>
          <PlusIcon aria-hidden="true" />
          {t("wizard.addCharacter")}
        </button>
      )}

      <div className="new-rows">
        {player && (
          <Row
            label={t("app.newStory.profile")}
            value={t(hasProfileText(wizard.characters[0].profile) ? "app.newStory.filled" : "app.newStory.optional")}
            onClick={onOpenProfile}
          />
        )}
        <CategoryRow
          catalog={catalog}
          id="player_agency"
          label={t("wizard.labels.playerAgency")}
          value={wizard.playerAgency}
          onSelect={(value) => dispatch(fieldChanged({ field: "playerAgency", value }))}
        />
      </div>
    </>
  );
}
