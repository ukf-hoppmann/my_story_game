// The proposal: the opening, and what can still be changed before it begins.
import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import type { WorldEntity } from "@web/api/types";
import { PROFILE_FIELDS, profileFieldText, profileTexts } from "@web/components/CharacterProfile/characterProfile";
import { Paragraphs } from "@web/components/Paragraphs";
import { useWizardDispatch, useWizardSelector } from "@web/features/wizard/hooks";
import {
  characterRemovalToggled,
  characterRoleChanged,
  editedMainQuest,
  fieldChanged,
  itemRemovalToggled,
} from "@web/features/wizard/wizardSlice";
import { ChoiceSheet } from "../../ui/Sheet";
import { Row } from "./parts";

function CharacterCard({ entity, onEdit }: { entity: WorldEntity; onEdit: () => void }) {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const id = useId();
  const decision = useWizardSelector((state) => state.wizard.characterDecisions[entity.id]);
  if (!decision) return null;

  const profile = decision.profile ?? profileTexts(entity.profile);
  const known = [decision.description ?? entity.description, ...PROFILE_FIELDS.map((field) => profileFieldText(t, profile, field))]
    .filter((text) => text.trim())
    .join(" · ");
  const role = (next: "player" | "npc") => () => dispatch(characterRoleChanged({ entityId: entity.id, role: next }));

  return (
    <div className="new-card" role="group" aria-labelledby={id}>
      <h3 id={id} className={decision.removed ? "new-name new-name--removed" : "new-name"}>
        {entity.label}
      </h3>
      {!decision.removed && <p className="new-known">{known || t("characterProfile.empty")}</p>}
      <div className="new-chips">
        <button type="button" aria-pressed={decision.role === "player"} onClick={role("player")}>
          {t("wizard.rolePlayer")}
        </button>
        <button type="button" aria-pressed={decision.role === "npc"} onClick={role("npc")}>
          {t("wizard.roleNpc")}
        </button>
        <button type="button" aria-pressed={decision.removed} onClick={() => dispatch(characterRemovalToggled(entity.id))}>
          {t("common.remove")}
        </button>
      </div>
      {!decision.removed && (
        <button type="button" className="new-link" onClick={onEdit}>
          {t("wizard.characterTexts", { name: entity.label })}
        </button>
      )}
    </div>
  );
}

function Items({ items }: { items: WorldEntity[] }) {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const decisions = useWizardSelector((state) => state.wizard.itemDecisions);
  const [openId, setOpenId] = useState<string | null>(null);
  const open = items.find((item) => item.id === openId);
  const choices = [
    { value: "keep", label: t("app.newStory.keep") },
    { value: "remove", label: t("common.remove") },
  ];

  return (
    <section>
      <h2 className="new-heading">{t("wizard.labels.items")}</h2>
      <div className="new-rows">
        {items.map((item) => (
          <Row
            key={item.id}
            label={item.label}
            value={decisions[item.id]?.removed ? t("common.remove") : t("app.newStory.keep")}
            onClick={() => setOpenId(item.id)}
          />
        ))}
      </div>
      {open && (
        <ChoiceSheet
          title={open.label}
          choices={choices}
          selected={decisions[open.id]?.removed ? "remove" : "keep"}
          onPick={(value) => {
            if ((value === "remove") !== Boolean(decisions[open.id]?.removed)) dispatch(itemRemovalToggled(open.id));
          }}
          onClose={() => setOpenId(null)}
        />
      )}
    </section>
  );
}

export function ReviewStep({
  onEditQuest,
  onEditCharacter,
}: {
  onEditQuest: () => void;
  onEditCharacter: (entityId: string) => void;
}) {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const wizard = useWizardSelector((state) => state.wizard);
  const proposal = wizard.proposal;
  if (!proposal) return null;

  const quest = editedMainQuest(wizard);
  const characters = proposal.world.entities.filter((entity) => entity.kind === "character");
  const items = proposal.world.entities.filter((entity) => entity.kind === "item");

  return (
    <>
      <div className="narrator-box new-opening">
        <Paragraphs text={proposal.openingNarration} />
        <span className="narrator-turn">{t("app.play.opening")}</span>
      </div>
      <div className="new-field">
        <label htmlFor="new-run-name">{t("wizard.labels.runName")}</label>
        <input
          id="new-run-name"
          type="text"
          value={wizard.runName}
          onChange={(event) => dispatch(fieldChanged({ field: "runName", value: event.target.value }))}
        />
      </div>
      {(quest || wizard.questsEnabled) && (
        <section>
          <h2 className="new-heading">{t("wizard.mainQuest.heading")}</h2>
          {quest ? (
            <div className="new-card">
              <h3 className="new-quest-title">{quest.title}</h3>
              <p className="new-known">{quest.description}</p>
              <button type="button" className="new-link" onClick={onEditQuest}>
                {t("app.newStory.editQuest")}
              </button>
            </div>
          ) : (
            <p className="new-hint">{t("wizard.mainQuest.none")}</p>
          )}
        </section>
      )}
      {characters.length > 0 && (
        <section className="new-group">
          <h2 className="new-heading">{t("wizard.labels.characters")}</h2>
          {characters.map((entity) => (
            <CharacterCard key={entity.id} entity={entity} onEdit={() => onEditCharacter(entity.id)} />
          ))}
        </section>
      )}
      {items.length > 0 && <Items items={items} />}
      <p className="new-hint">{t("wizard.laterHint")}</p>
    </>
  );
}
