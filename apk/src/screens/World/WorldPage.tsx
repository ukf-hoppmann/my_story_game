// The page „Welt": a list per area, and a page per entry and per fact. „Back"
// leads to the former page, at last to the list where it was left.
import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, Route, Routes, useLocation, useNavigate, useParams } from "react-router-dom";
import type { CharacterEditing } from "@web/features/world/useCharacterEditor";
import { knowledgeTurnRange, turnShown, type ScopeFilter } from "@web/features/world/worldModel";
import { ChevronDownIcon } from "@web/icons";
import { useBackHandler, useGoBack } from "../../ui/back";
import type { GamePageProps } from "../../ui/gamePage";
import { paths } from "../../ui/paths";
import { EmptyState } from "../../ui/states";
import { EntryPage } from "./EntryPage";
import { FactPage } from "./FactPage";
import type { WorldPages } from "./parts";
import { AreaBar, EntityList, FactList, type Area } from "./WorldList";
import "./World.css";

/** A page that was left, and how far it was scrolled. */
interface Visit {
  path: string;
  scroll: number;
}

/** What each step carries: the way back, and where the shown page stood. */
interface Step {
  trail?: Visit[];
  scroll?: number;
}

export function WorldPage({ runId, doc, session }: GamePageProps) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const base = paths.game(runId, "world");
  const isList = location.pathname.replace(/\/$/, "") === base;
  const step = (location.state ?? {}) as Step;
  const trail = step.trail ?? [];

  const [area, setArea] = useState<Area>("characters");
  const [scope, setScope] = useState<ScopeFilter>("all");
  // null follows the newest turn, so a new turn moves the slider along.
  const [pinnedTurn, setPinnedTurn] = useState<number | null>(null);
  const listScroll = useRef(0);
  const scroller = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    if (scroller.current) scroller.current.scrollTop = step.scroll ?? (isList ? listScroll.current : 0);
    // Only on another step; a change of the game must not move the page.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.key]);

  function open(path: string) {
    const scroll = scroller.current?.scrollTop ?? 0;
    if (isList) listScroll.current = scroll;
    // Replaced: the way back is kept here, not in a history nothing else reads.
    void navigate(path, { replace: true, state: { trail: [...trail, { path: location.pathname, scroll }] } satisfies Step });
  }

  function back() {
    const former = trail.at(-1);
    void navigate(former?.path ?? base, {
      replace: true,
      state: { trail: trail.slice(0, -1), scroll: former?.scroll } satisfies Step,
    });
  }
  useBackHandler(isList ? null : back);

  const { world, story } = doc.game_state;
  const range = knowledgeTurnRange(world, story.current_turn_sequence);
  const turn = turnShown(range, pinnedTurn);
  const pages: WorldPages = {
    world,
    turn,
    openEntry: (entity) => open(`${base}/entry/${encodeURIComponent(entity.id)}`),
    openFact: (factId) => open(`${base}/fact/${encodeURIComponent(factId)}`),
  };
  const editing = { runId, revision: doc.game_state.revision, turnRunning: session.turnRunning, onConflict: session.refetch };

  const turnControl = world.knowledge.length > 0 && (
    <label className="world-turn">
      <span>{t("play.world.turnLabel")}</span>
      <output>
        {turn >= story.current_turn_sequence
          ? t("play.world.turnValueCurrent", { turn })
          : t("play.world.turnValue", { turn })}
      </output>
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
    </label>
  );

  return (
    <>
      {isList && (
        <AreaBar
          area={area}
          onPick={(next) => {
            setArea(next);
            listScroll.current = 0;
            if (scroller.current) scroller.current.scrollTop = 0;
          }}
        />
      )}
      <div className="page world-page" ref={scroller}>
        {session.trackingOff && (
          <p className="world-note" role="note">
            {t("play.world.trackingOff")}
          </p>
        )}
        {!isList && <BackRow />}
        <Routes>
          <Route
            index
            element={
              area === "facts" ? (
                <FactList pages={pages} scope={scope} onScope={setScope} />
              ) : (
                <EntityList pages={pages} area={area} />
              )
            }
          />
          <Route path="entry/:id" element={<EntryRoute pages={pages} editing={editing} turnControl={turnControl} />} />
          <Route path="fact/:id" element={<FactRoute pages={pages} turnControl={turnControl} />} />
          <Route path="*" element={<Navigate to={base} replace />} />
        </Routes>
      </div>
    </>
  );
}

function BackRow() {
  const { t } = useTranslation();
  const goBack = useGoBack();
  return (
    <button type="button" className="world-back" onClick={goBack}>
      <ChevronDownIcon className="icon-left" aria-hidden="true" />
      {t("common.back")}
    </button>
  );
}

function Missing() {
  const { t } = useTranslation();
  return <EmptyState>{t("app.world.missing")}</EmptyState>;
}

function EntryRoute({
  pages,
  editing,
  turnControl,
}: {
  pages: WorldPages;
  editing: CharacterEditing;
  turnControl: ReactNode;
}) {
  const { id } = useParams();
  const entity = pages.world.entities.find((item) => item.id === id);
  if (!entity) return <Missing />;
  return (
    <>
      {turnControl}
      <EntryPage key={entity.id} pages={pages} entity={entity} editing={editing} />
    </>
  );
}

function FactRoute({ pages, turnControl }: { pages: WorldPages; turnControl: ReactNode }) {
  const { id } = useParams();
  const fact = pages.world.facts.find((item) => item.id === id);
  if (!fact) return <Missing />;
  return (
    <>
      {turnControl}
      <FactPage pages={pages} fact={fact} />
    </>
  );
}
