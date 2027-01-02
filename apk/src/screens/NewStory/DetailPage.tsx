// A page of its own above a step: the profile, the main quest, or what the
// proposal says about one character. Every change is taken over at once.
import { useId } from "react";
import { useTranslation } from "react-i18next";
import { CHARACTER_DESCRIPTION_MAX_LENGTH, profileTexts } from "@web/components/CharacterProfile/characterProfile";
import { ProfileFields } from "@web/components/CharacterProfile/ProfileFields";
import { MainQuestFields } from "@web/components/MainQuestFields/MainQuestFields";
import { useWizardDispatch, useWizardSelector } from "@web/features/wizard/hooks";
import {
  characterDescriptionEdited,
  characterProfileChanged,
  characterProfileEdited,
  editedMainQuest,
  mainQuestEdited,
  mainQuestStagesEdited,
} from "@web/features/wizard/wizardSlice";
import { TopBar } from "../../ui/TopBar";
import { ActionBar } from "./parts";

export type Detail = { kind: "profile" } | { kind: "quest" } | { kind: "character"; entityId: string };

function OwnProfile() {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const profile = useWizardSelector((state) => state.wizard.characters[0].profile);
  return (
    <>
      <ProfileFields value={profile} onChange={(field, value) => dispatch(characterProfileChanged({ index: 0, field, value }))} />
      <p className="new-hint">{t("characterProfile.hint")}</p>
    </>
  );
}

function Quest() {
  const dispatch = useWizardDispatch();
  const quest = useWizardSelector((state) => editedMainQuest(state.wizard));
  if (!quest) return null;
  return (
    <MainQuestFields
      quest={quest}
      onTextChange={(field, value) => dispatch(mainQuestEdited({ field, value }))}
      onStagesChange={(stages) => dispatch(mainQuestStagesEdited(stages))}
    />
  );
}

function Character({ entityId }: { entityId: string }) {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const id = useId();
  const decision = useWizardSelector((state) => state.wizard.characterDecisions[entityId]);
  const entity = useWizardSelector((state) => state.wizard.proposal?.world.entities.find((item) => item.id === entityId));
  if (!entity) return null;
  return (
    <>
      <div className="new-field">
        <label htmlFor={id}>{t("characterProfile.description")}</label>
        <textarea
          id={id}
          rows={4}
          maxLength={CHARACTER_DESCRIPTION_MAX_LENGTH}
          value={decision?.description ?? entity.description}
          onChange={(event) => dispatch(characterDescriptionEdited({ entityId, value: event.target.value }))}
        />
      </div>
      <ProfileFields
        value={decision?.profile ?? profileTexts(entity.profile)}
        onChange={(field, value) => dispatch(characterProfileEdited({ entityId, field, value }))}
      />
      <p className="new-hint">{t("characterProfile.hint")}</p>
    </>
  );
}

export function DetailPage({ detail, onClose }: { detail: Detail; onClose: () => void }) {
  const { t } = useTranslation();
  const label = useWizardSelector((state) =>
    detail.kind === "character"
      ? state.wizard.proposal?.world.entities.find((item) => item.id === detail.entityId)?.label
      : undefined,
  );
  const title =
    detail.kind === "profile" ? t("app.newStory.profile") : detail.kind === "quest" ? t("wizard.mainQuest.heading") : (label ?? "");

  return (
    <div className="new-detail">
      <TopBar title={title} />
      <div className="page new-body">
        {detail.kind === "profile" && <OwnProfile />}
        {detail.kind === "quest" && <Quest />}
        {detail.kind === "character" && <Character entityId={detail.entityId} />}
      </div>
      <ActionBar>
        <button type="button" className="app-button app-button--gold" onClick={onClose}>
          {t("app.newStory.done")}
        </button>
      </ActionBar>
    </div>
  );
}
