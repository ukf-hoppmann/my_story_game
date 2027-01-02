// Pieces the list and the detail pages share.
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import type { Fact, WorldEntity, WorldState } from "@web/api/types";
import { knowersOf } from "@web/features/world/worldModel";
import { ChevronDownIcon } from "@web/icons";
import { visibilityText } from "./visibilityText";

/** Where the pages lead, and the turn whose knowledge they show. */
export interface WorldPages {
  world: WorldState;
  turn: number;
  /** Chooses that turn; nothing in a world without knowledge. */
  turnControl: ReactNode;
  openEntry: (entity: WorldEntity) => void;
  openFact: (factId: string) => void;
}

/** A whole line that leads to another page. */
export function Row({ icon, aside, onClick, children }: { icon?: ReactNode; aside?: ReactNode; onClick: () => void; children: ReactNode }) {
  return (
    <button type="button" className="world-row" onClick={onClick}>
      {icon && <span className="world-row-icon">{icon}</span>}
      <span className="world-row-text">{children}</span>
      {aside && <span className="world-row-aside">{aside}</span>}
      <ChevronDownIcon className="icon-right world-row-chevron" aria-hidden="true" />
    </button>
  );
}

export function Section({ title, count, children }: { title: string; count?: ReactNode; children: ReactNode }) {
  return (
    <section className="world-section">
      <h3>
        {title}
        {count !== undefined && <span>{count}</span>}
      </h3>
      {children}
    </section>
  );
}

export function Visibility({ world, fact }: { world: WorldState; fact: Pick<Fact, "visibility"> }) {
  const { t } = useTranslation();
  return <span className="world-pill">{visibilityText(t, world, fact)}</span>;
}

/** The figures that know or knew a fact, each leading to its page. */
export function Knowers({ pages, factId }: { pages: WorldPages; factId: string }) {
  const { t } = useTranslation();
  const knowers = knowersOf(pages.world, factId, pages.turn);
  if (knowers.length === 0) {
    return <p className="world-empty">{t("play.world.nobodyKnows")}</p>;
  }
  return (
    <div className="world-rows">
      {knowers.map(({ entry, actor, status }) => (
        <Row key={actor.id} onClick={() => pages.openEntry(actor)}>
          <strong>{actor.label}</strong>
          <small className={status === "forgotten" ? "world-forgotten" : undefined}>
            {status === "forgotten"
              ? t("play.world.knownSpan", { from: entry.learned_at, to: entry.forgotten_at })
              : t("play.world.knownSince", { turn: entry.learned_at })}
          </small>
        </Row>
      ))}
    </div>
  );
}

/** Entries that are history only, each with the turn it left the world. */
export function History({ items }: { items: { id: string; text: string; since: number }[] }) {
  const { t } = useTranslation();
  if (items.length === 0) return null;
  return (
    <details className="world-history">
      <summary>
        {t("play.world.history.title")} <span>{items.length}</span>
      </summary>
      <ul>
        {items.map((item) => (
          <li key={item.id}>
            <span>{item.text}</span>
            <small>{t("play.world.history.since", { turn: item.since })}</small>
          </li>
        ))}
      </ul>
    </details>
  );
}
