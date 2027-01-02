// Everything the world holds about one entry.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { WorldEntity } from "@web/api/types";
import {
  PROFILE_FIELDS,
  profileFieldText,
  profileTexts,
} from "@web/components/CharacterProfile/characterProfile";
import { ENTITY_KIND_ICON } from "@web/components/entityKindIcon";
import type { CharacterEditing } from "@web/features/world/useCharacterEditor";
import {
  factsAbout,
  holdsKnowledge,
  isInactive,
  KNOWLEDGE_FILTERS,
  knowledgeOf,
  relationsOf,
  shownQuantity,
  type KnowledgeFilter,
} from "@web/features/world/worldModel";
import { EmptyState } from "../../ui/states";
import { CharacterEditor } from "./CharacterEditor";
import { Knowers, Row, Section, Visibility, type WorldPages } from "./parts";

export function EntryPage({ pages, entity, editing }: { pages: WorldPages; entity: WorldEntity; editing: CharacterEditing }) {
  const { t } = useTranslation();
  const [editorOpen, setEditorOpen] = useState(false);
  const { world } = pages;
  const Icon = ENTITY_KIND_ICON[entity.kind];

  if (isInactive(entity)) {
    return (
      <>
        <h2>{entity.label}</h2>
        <EmptyState>{t("app.world.inactive", { turn: entity.inactive_at })}</EmptyState>
      </>
    );
  }
  const relations = relationsOf(world, entity.id);
  const about = factsAbout(world, entity.id);

  return (
    <>
      <div className="world-entry-head">
        <span className="world-row-icon">
          <Icon aria-hidden="true" />
        </span>
        <h2>{entity.label}</h2>
      </div>
      <p className="world-pills">
        <span className={entity.actor?.role === "player" ? "world-pill world-pill--player" : "world-pill"}>
          {entity.actor ? t(`play.role.${entity.actor.role}`) : t(`play.world.kind.${entity.kind}`)}
        </span>
        {world.scene_location_ids.includes(entity.id) && (
          <span className="world-pill world-pill--scene">{t("play.world.currentScene")}</span>
        )}
        {entity.aliases.length > 0 && <span>{t("play.world.aliases", { names: entity.aliases.join(", ") })}</span>}
      </p>

      {entity.description && <p className="world-description">{entity.description}</p>}
      {entity.kind === "character" && <Profile entity={entity} onEdit={() => setEditorOpen(true)} />}
      {editorOpen && <CharacterEditor entity={entity} editing={editing} onClose={() => setEditorOpen(false)} />}

      {entity.conditions.length > 0 && (
        <Section title={t("play.world.sections.conditions")} count={entity.conditions.length}>
          <ul className="world-cards">
            {entity.conditions.map((condition) => (
              <li key={condition.name}>
                <strong>{condition.name}</strong>
                {condition.description && <span>{condition.description}</span>}
              </li>
            ))}
          </ul>
        </Section>
      )}

      <Section title={t("play.world.sections.relations")} count={relations.length}>
        {relations.length === 0 ? (
          <p className="world-empty">{t("play.world.noRelations")}</p>
        ) : (
          <div className="world-rows">
            {relations.map(({ link, direction, other }) => {
              const quantity = shownQuantity(link);
              return (
                <Row key={link.id} onClick={() => pages.openEntry(other)}>
                  <small>{t(`play.world.relation.${link.kind}.${direction}`)}</small>
                  <strong>
                    {other.label}
                    {quantity !== null && <span className="world-quantity">{t("play.world.quantity", { count: quantity })}</span>}
                  </strong>
                  {link.description && <small>{link.description}</small>}
                </Row>
              );
            })}
          </div>
        )}
      </Section>

      {holdsKnowledge(world, entity) && <Knowledge pages={pages} actorId={entity.id} />}

      <Section title={t("play.world.sections.factsAbout", { name: entity.label })} count={about.length}>
        {/* Once per page: the knowledge section above has it already. */}
        {about.length > 0 && !holdsKnowledge(world, entity) && pages.turnControl}
        {about.length === 0 ? (
          <p className="world-empty">{t("play.world.noFactsAbout")}</p>
        ) : (
          about.map((fact) => (
            <div className="world-fact" key={fact.id}>
              <div className="world-rows">
                <Row onClick={() => pages.openFact(fact.id)}>
                  <span className="world-statement">{fact.statement}</span>
                </Row>
              </div>
              <Visibility world={world} fact={fact} />
              <h4>{t("play.world.knowers")}</h4>
              <Knowers pages={pages} factId={fact.id} />
            </div>
          ))
        )}
      </Section>
    </>
  );
}

function Profile({ entity, onEdit }: { entity: WorldEntity; onEdit: () => void }) {
  const { t } = useTranslation();
  const profile = profileTexts(entity.profile);
  const filled = PROFILE_FIELDS.filter((field) => profile[field]);
  return (
    <Section title={t("characterProfile.title")}>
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
      <button type="button" className="app-button" onClick={onEdit}>
        {t("characterProfile.edit")}
      </button>
    </Section>
  );
}

function Knowledge({ pages, actorId }: { pages: WorldPages; actorId: string }) {
  const { t } = useTranslation();
  const [filter, setFilter] = useState<KnowledgeFilter>("all");
  const entries = knowledgeOf(pages.world, actorId, pages.turn);
  const known = entries.filter((item) => item.status === "known").length;
  const shown = entries.filter((item) => filter === "all" || item.status === filter);

  return (
    <Section
      title={t("play.world.sections.knowledge")}
      count={t("play.world.knowledgeCounts", { known, forgotten: entries.length - known })}
    >
      {pages.turnControl}
      {entries.length > 0 && (
        <div className="world-segments" role="group" aria-label={t("play.world.filterLabel")}>
          {KNOWLEDGE_FILTERS.map((value) => (
            <button key={value} type="button" aria-pressed={filter === value} onClick={() => setFilter(value)}>
              {t(`play.world.filter.${value}`)}
            </button>
          ))}
        </div>
      )}
      {entries.length === 0 ? (
        <p className="world-empty">{t("play.world.noKnowledge")}</p>
      ) : shown.length === 0 ? (
        <p className="world-empty">{t("play.world.noEntriesForFilter")}</p>
      ) : (
        <div className="world-rows">
          {shown.map(({ entry, fact, status }) => (
            <Row key={fact.id} onClick={() => pages.openFact(fact.id)}>
              <span className="world-statement">{fact.statement}</span>
              <small>
                {t("play.world.learnedAt", { turn: entry.learned_at })}
                {status === "forgotten" && (
                  <span className="world-forgotten"> · {t("play.world.forgottenAt", { turn: entry.forgotten_at })}</span>
                )}
              </small>
              <span>
                <Visibility world={pages.world} fact={fact} />
              </span>
            </Row>
          ))}
        </div>
      )}
    </Section>
  );
}
