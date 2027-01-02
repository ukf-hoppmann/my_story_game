// The frame of one game: head, bar and one playing session that all its pages
// share, so that changing the page loses nothing.
import { useEffect, useRef, useState, type ComponentType } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { usePlaySession } from "@web/features/play/usePlaySession";
import { BookIcon, ChevronDownIcon, GlobeIcon, ScrollIcon, SlidersIcon, TargetIcon } from "@web/icons";
import { ChroniclePage } from "../screens/Chronicle/ChroniclePage";
import { GoalsPage } from "../screens/Goals/GoalsPage";
import { Story } from "../screens/Play/Story";
import type { ReadingPosition } from "../screens/Play/useStickToEnd";
import { StorySettingsPage } from "../screens/StorySettings/StorySettingsPage";
import { WorldPage } from "../screens/World/WorldPage";
import { AccountMenuButton, TextSizeButton } from "../ui/account";
import { useGoBack } from "../ui/back";
import type { GamePageProps } from "../ui/gamePage";
import { useLayout } from "../ui/layout";
import { useLeave } from "../ui/leave";
import { paths, type GamePage } from "../ui/paths";
import { LoadState } from "../ui/states";
import { TopBar } from "../ui/TopBar";
import { useKeyboardOpen } from "../ui/useKeyboardOpen";
import { useStoredDraft } from "./useStoredDraft";

const PAGES: Record<Exclude<GamePage, "story">, ComponentType<GamePageProps>> = {
  world: WorldPage,
  goals: GoalsPage,
  chronicle: ChroniclePage,
  style: StorySettingsPage,
};

const TABS = [
  { page: "story", label: "play.nav.story", Icon: BookIcon },
  { page: "world", label: "play.nav.world", Icon: GlobeIcon },
  { page: "goals", label: "play.nav.goals", Icon: TargetIcon },
  { page: "chronicle", label: "play.nav.chronicle", Icon: ScrollIcon },
  { page: "style", label: "app.nav.style", Icon: SlidersIcon },
] as const;

export function GameFrame() {
  const { runId = "", page: requested } = useParams<{ runId: string; page?: string }>();
  // Another game gets a session of its own.
  return <Game key={runId} runId={runId} requested={requested ?? "story"} />;
}

function Game({ runId, requested }: { runId: string; requested: string }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const keyboard = useKeyboardOpen();
  const layout = useLayout();
  const goBack = useGoBack();
  const leave = useLeave();
  // The page beside which the story was last seen on a wide window.
  const [storyBeside, setStoryBeside] = useState<string | null>(null);
  const session = usePlaySession({
    runId,
    onStarted: (startedId) => navigate(paths.game(startedId), { replace: true }),
    // The page „Ziele“ asks with a sheet before it gives a quest up.
    confirmAbandon: () => true,
  });
  useStoredDraft(runId, session);
  const readingPosition: ReadingPosition = useRef(null);

  // A game still in the cache may be old: ask on every visit.
  const cached = useRef(session.doc !== undefined);
  const { refetch } = session;
  useEffect(() => {
    if (cached.current) void refetch();
    // Once per visit.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const { doc } = session;
  if (!doc) {
    return (
      <main className="page-shell">
        <TopBar title={t("play.brandFallback")} />
        <LoadState error={session.error} onRetry={refetch} fallbackKey="play.loadError" loadingText={t("play.loading")} />
      </main>
    );
  }

  const tabs = TABS.filter(
    ({ page }) => !(page === "goals" && session.questsOff) && !(page === "style" && doc.game_run.status !== "active"),
  );
  const current = tabs.find((tab) => tab.page === requested) ?? tabs[0];
  const page = current.page;
  const Page = page === "story" ? null : PAGES[page];
  const turn = doc.game_state.story.current_turn_sequence;
  const wide = layout !== "compact";
  const split = layout === "split";
  // A story seen beside a page stays when the window narrows, so its open list
  // and picture stay too, until another page is chosen.
  const beside = split || storyBeside === page ? page : null;
  if (beside !== storyBeside) setStoryBeside(beside);
  // A page with unsaved changes asks first (ui/leave). The button of the open
  // page leads back from its deeper pages.
  const show = (target: GamePage) => {
    const path = paths.game(runId, target);
    if (path !== pathname) leave(() => navigate(path, { replace: true }));
  };

  // Story, page and bar keep their places here at every width, so that nothing
  // is drawn anew when the window changes; App.css arranges them.
  return (
    <main
      className="page-shell game"
      data-layout={layout}
      data-page={page}
      data-side={split && Page ? "" : undefined}
      data-bottom-bar={!wide && !keyboard ? "" : undefined}
    >
      <div className="game-head">
        <TopBar
          title={doc.game_run.name}
          subtitle={doc.game_run.status === "draft" ? t("library.status.draft") : t("play.turnBadge", { turn })}
          back={!wide}
        >
          <TextSizeButton />
          <AccountMenuButton />
        </TopBar>
        {Boolean(session.error) && <LoadState error={session.error} onRetry={refetch} fallbackKey="play.loadError" />}
      </div>
      {(!Page || beside !== null) && (
        <div className="game-story">
          <Story runId={runId} doc={doc} session={session} positionRef={readingPosition} />
        </div>
      )}
      {Page && (
        <div className="game-side">
          {split && (
            <div className="game-side-head">
              <h2>{t(current.label)}</h2>
            </div>
          )}
          <Page runId={runId} doc={doc} session={session} />
        </div>
      )}
      {/* The keyboard takes the bar below, not the one at the side. */}
      {(wide || !keyboard) && (
        <nav className="game-nav" aria-label={t("app.nav.game")}>
          {wide && (
            <button type="button" className="game-nav-back" aria-label={t("common.back")} onClick={goBack}>
              <ChevronDownIcon className="icon-left" aria-hidden="true" />
            </button>
          )}
          {tabs.map(({ page: target, label, Icon }) => (
            <button key={target} type="button" aria-current={target === page ? "page" : undefined} onClick={() => show(target)}>
              <Icon aria-hidden="true" />
              <span>{t(label)}</span>
            </button>
          ))}
        </nav>
      )}
    </main>
  );
}
