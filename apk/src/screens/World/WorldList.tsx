// The list of one area: figures, places, things, or facts.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { WorldEntity } from "@web/api/types";
import { ENTITY_KIND_ICON } from "@web/components/entityKindIcon";
import {
  activeFacts,
  entitiesOfTab,
  entityTraits,
  factInactiveSince,
  historyEntitiesOfTab,
  historyFacts,
  knowersOf,
  SCOPE_FILTERS,
  type EntityTabId,
  type ScopeFilter,
} from "@web/features/world/worldModel";
import { ChoiceSheet } from "../../ui/Sheet";
import { EmptyState } from "../../ui/states";
import { History, Row, Section, Visibility, type WorldPages } from "./parts";
import { isHere } from "./presence";
import { visibilityText } from "./visibilityText";

export type Area = "characters" | "locations" | "items" | "facts";

const AREAS: { id: Area; label: string }[] = [
  { id: "characters", label: "play.world.tabs.characters" },
  { id: "locations", label: "play.world.tabs.locations" },
  { id: "items", label: "app.world.items" },
  { id: "facts", label: "play.world.tabs.facts" },
];

export function AreaBar({ area, onPick }: { area: Area; onPick: (area: Area) => void }) {
  const { t } = useTranslation();
  return (
    <div className="world-areas" role="group" aria-label={t("app.world.areas")}>
      {AREAS.map(({ id, label }) => (
        <button key={id} type="button" aria-pressed={id === area} onClick={() => onPick(id)}>
          {t(label)}
        </button>
      ))}
    </div>
  );
}

function EntityRows({ pages, entities }: { pages: WorldPages; entities: WorldEntity[] }) {
  const { t } = useTranslation();
  return (
    <div className="world-rows">
      {entities.map((entity) => {
        const Icon = ENTITY_KIND_ICON[entity.kind];
        const traits = entityTraits(pages.world, entity).map((part) => ("text" in part ? part.text : t(part.key, part.params)));
        return (
          <Row
            key={entity.id}
            icon={<Icon aria-hidden="true" />}
            aside={isHere(pages.world, entity) && t("app.world.here")}
            onClick={() => pages.openEntry(entity)}
          >
            <strong>
              {entity.label}
              {entity.actor?.role === "player" && <span className="world-pill world-pill--player">{t("play.world.you")}</span>}
            </strong>
            <small className="world-one-line">{entity.description || traits.join(" · ")}</small>
          </Row>
        );
      })}
    </div>
  );
}

const historyOfTabs = (pages: WorldPages, tabs: EntityTabId[]) =>
  tabs
    .flatMap((tab) => historyEntitiesOfTab(pages.world, tab))
    .map((entity) => ({ id: entity.id, text: entity.label, since: entity.inactive_at ?? 0 }));

/** Creatures and groups stand below the figures. */
export function EntityList({ pages, area }: { pages: WorldPages; area: EntityTabId }) {
  const { t } = useTranslation();
  const entities = entitiesOfTab(pages.world, area);
  const others = area === "characters" ? entitiesOfTab(pages.world, "others") : [];
  return (
    <>
      {entities.length > 0 ? (
        <EntityRows pages={pages} entities={entities} />
      ) : (
        <EmptyState>{t(`play.world.empty.${area}`)}</EmptyState>
      )}
      {others.length > 0 && (
        <Section title={t("play.world.tabs.others")}>
          <EntityRows pages={pages} entities={others} />
        </Section>
      )}
      <History items={historyOfTabs(pages, area === "characters" ? ["characters", "others"] : [area])} />
    </>
  );
}

export function FactList({ pages, scope, onScope }: { pages: WorldPages; scope: ScopeFilter; onScope: (scope: ScopeFilter) => void }) {
  const { t } = useTranslation();
  const [choosing, setChoosing] = useState(false);
  const { world, turn } = pages;
  const all = activeFacts(world);
  const facts = all.filter((fact) => scope === "all" || fact.visibility.scope === scope);

  return (
    <>
      <button type="button" className="world-filter" onClick={() => setChoosing(true)}>
        {t("play.world.visibilityLabel")}: <strong>{t(`play.world.visibility.${scope}`)}</strong>
        <span aria-hidden="true">▾</span>
      </button>
      {choosing && (
        <ChoiceSheet
          title={t("play.world.visibilityLabel")}
          choices={SCOPE_FILTERS.map((value) => ({ value, label: t(`play.world.visibility.${value}`) }))}
          selected={scope}
          onPick={onScope}
          onClose={() => setChoosing(false)}
        />
      )}
      {facts.length === 0 ? (
        <EmptyState>{all.length === 0 ? t("play.world.noFacts") : t("play.world.noEntriesForFilter")}</EmptyState>
      ) : (
        <div className="world-rows">
          {facts.map((fact) => {
            const subject = world.entities.find((entity) => entity.id === fact.subject_id);
            const knowers = knowersOf(world, fact.id, turn).filter((knower) => knower.status === "known");
            return (
              <Row key={fact.id} onClick={() => pages.openFact(fact.id)}>
                <span className="world-statement">{fact.statement}</span>
                <small>{[subject?.label, visibilityText(t, world, fact)].filter(Boolean).join(" · ")}</small>
                {knowers.length > 0 && (
                  <small>
                    {t("play.world.knowers")}: {knowers.map((knower) => knower.actor.label).join(", ")}
                  </small>
                )}
              </Row>
            );
          })}
        </div>
      )}
      <History
        items={historyFacts(world).map((fact) => ({ id: fact.id, text: fact.statement, since: factInactiveSince(world, fact) }))}
      />
      <Section title={t("play.world.sections.rules")} count={world.rules.length}>
        {world.rules.length === 0 ? (
          <p className="world-empty">{t("play.world.noRules")}</p>
        ) : (
          <ul className="world-cards">
            {world.rules.map((rule) => (
              <li key={rule.id}>
                <span className="world-statement">{rule.statement}</span>
                <Visibility world={world} fact={rule} />
              </li>
            ))}
          </ul>
        )}
      </Section>
    </>
  );
}
