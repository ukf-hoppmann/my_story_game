import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import type { WorldEntity, WorldState } from "../../../api/types";
import { Tabs } from "../../../components/Tabs/Tabs";
import type { CharacterEditing } from "./CharacterProfileSection";
import { EntityDetail } from "./EntityDetail";
import { FactsTab } from "./FactsTab";
import { KnowledgeMatrix } from "./KnowledgeMatrix";
import { HistorySection } from "./WorldParts";
import { activeFacts, entitiesOfTab, entityTraits, historyEntitiesOfTab, knowledgeTurnRange, tabOfEntity, type EntityTabId, type TraitPart } from "../../../features/world/worldModel";
import "./WorldView.css";

type WorldTabId = EntityTabId | "facts" | "knowledge";
const ENTITY_TABS: EntityTabId[] = ["characters", "locations", "items", "others"];

interface WorldTabDef {
  id: WorldTabId;
  count: number;
  render: () => ReactNode;
}

export interface WorldViewProps {
  world: WorldState;
  /** The story's current turn sequence — the slider's default position. */
  currentTurn: number;
  trackingOff?: boolean;
  /** Lets the user change characters; without it the view is read-only. */
  editing?: CharacterEditing;
}

/**
 * The Welt tab of the Play screen: topic tabs, per entity tab a list with
 * one or two main traits on the left and the full entry on the right.
 * Shows everything the world holds, including forgotten knowledge and
 * every visibility — nothing is hidden from the viewer yet.
 */
export function WorldView({ world, currentTurn, trackingOff = false, editing }: WorldViewProps) {
  const { t } = useTranslation();
  const [tab, setTab] = useState<WorldTabId>("characters");
  const [selection, setSelection] = useState<Partial<Record<EntityTabId, string>>>({});
  // null follows the newest turn, so a new turn moves the slider along.
  const [pinnedTurn, setPinnedTurn] = useState<number | null>(null);

  const range = knowledgeTurnRange(world, currentTurn);
  const turn = pinnedTurn === null ? range.max : Math.min(Math.max(pinnedTurn, range.min), range.max);
  const hasKnowledge = world.knowledge.length > 0;

  const entityTab = (id: EntityTabId): WorldTabDef => ({
    id,
    count: entitiesOfTab(world, id).length,
    render: () => (
      <EntityBrowser
        world={world}
        tab={id}
        selectedId={selection[id]}
        onSelect={(entityId) => setSelection((current) => ({ ...current, [id]: entityId }))}
        turn={turn}
        turnRange={range}
        onOpen={openEntity}
        editing={editing}
      />
    ),
  });
  // One entry per tab: a new tab is one more entry here, nothing else.
  const defs: WorldTabDef[] = [
    ...ENTITY_TABS.map(entityTab),
    { id: "facts", count: activeFacts(world).length, render: () => <FactsTab world={world} turn={turn} onOpen={openEntity} /> },
    { id: "knowledge", count: world.knowledge.length, render: () => <KnowledgeMatrix world={world} turn={turn} /> },
  ];
  const tabs = defs.map(({ id, count }) => ({ id, label: t(`play.world.tabs.${id}`), count }));
  const active = defs.find((def) => def.id === tab) ?? defs[0];

  function openEntity(entity: WorldEntity) {
    const target = tabOfEntity(entity);
    setTab(target);
    setSelection((current) => ({ ...current, [target]: entity.id }));
  }

  return (
    <div className="world-view">
      <div className="world-head">
        <h1>{t("play.world.title")}</h1>
        {hasKnowledge && (
          <label className="world-slider">
            <span className="world-ctl-label">{t("play.world.turnLabel")}</span>
            <input
              type="range"
              min={range.min}
              max={range.max}
              value={turn}
              onChange={(event) => {
                const value = Number(event.target.value);
                setPinnedTurn(value >= range.max ? null : value);
              }}
            />
            <output>
              {turn >= currentTurn
                ? t("play.world.turnValueCurrent", { turn })
                : t("play.world.turnValue", { turn })}
            </output>
          </label>
        )}
      </div>
      {trackingOff && (
        <p className="world-note" role="note">
          {t("play.world.trackingOff")}
        </p>
      )}

      <Tabs tabs={tabs} activeId={tab} onChange={(id) => setTab(id as WorldTabId)} idPrefix="world">
        {active.render()}
      </Tabs>
    </div>
  );
}

interface EntityBrowserProps {
  world: WorldState;
  tab: EntityTabId;
  selectedId: string | undefined;
  onSelect: (id: string) => void;
  turn: number;
  turnRange: { min: number; max: number };
  onOpen: (entity: WorldEntity) => void;
  editing?: CharacterEditing;
}

function EntityBrowser({ world, tab, selectedId, onSelect, turn, turnRange, onOpen, editing }: EntityBrowserProps) {
  const { t } = useTranslation();
  const entities = entitiesOfTab(world, tab);
  const history = (
    <HistorySection
      items={historyEntitiesOfTab(world, tab).map((entity) => ({ id: entity.id, text: entity.label, since: entity.inactive_at ?? 0 }))}
    />
  );
  if (entities.length === 0) {
    return (
      <div className="world-wide">
        <p className="world-empty">{t(`play.world.empty.${tab}`)}</p>
        {history}
      </div>
    );
  }
  // A selection that left the world (or none yet) falls back to the first entry.
  const selected = entities.find((entity) => entity.id === selectedId) ?? entities[0];

  const renderTrait = (part: TraitPart) => ("text" in part ? part.text : t(part.key, part.params));

  return (
    <div className="world-browser">
      <nav className="world-list" aria-label={t("play.world.listLabel")}>
        {entities.map((entity) => (
          <button
            key={entity.id}
            type="button"
            className="world-list-item"
            aria-current={entity.id === selected.id}
            onClick={() => onSelect(entity.id)}
          >
            <span className="world-list-name">
              {entity.label}
              {entity.actor?.role === "player" && <span className="world-pill world-pill--player">{t("play.world.you")}</span>}
              {world.scene_location_ids.includes(entity.id) && (
                <span className="world-pill world-pill--scene">{t("play.world.scene")}</span>
              )}
            </span>
            <span className="world-list-trait">{entityTraits(world, entity).map(renderTrait).join(" · ")}</span>
          </button>
        ))}
      </nav>
      <EntityDetail
        world={world}
        entity={selected}
        turn={turn}
        turnRange={turnRange}
        onOpen={onOpen}
        editing={editing}
      />
      {history}
    </div>
  );
}
