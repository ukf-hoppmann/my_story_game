// The frame of one game: head, bar and one playing session that all its pages
// share, so that changing the page loses nothing.
import { useEffect, useRef, type ComponentType } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate, useParams } from "react-router-dom";
import { StageTargetPicker } from "@web/components/GoalStages/targetPicker";
import { usePlaySession } from "@web/features/play/usePlaySession";
import { BookIcon, GlobeIcon, ScrollIcon, SlidersIcon, TargetIcon } from "@web/icons";
import { ChroniclePage } from "../screens/Chronicle/ChroniclePage";
import { GoalsPage } from "../screens/Goals/GoalsPage";
import { Story } from "../screens/Play/Story";
import { StorySettingsPage } from "../screens/StorySettings/StorySettingsPage";
import { WorldPage } from "../screens/World/WorldPage";
import { AccountMenuButton, TextSizeButton } from "../ui/account";
import type { GamePageProps } from "../ui/gamePage";
import { useLeave } from "../ui/leave";
import { paths, type GamePage } from "../ui/paths";
import { SheetTargetPicker } from "../ui/SheetTargetPicker";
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
  const keyboard = useKeyboardOpen();
  const leave = useLeave();
  const session = usePlaySession({
    runId,
    onStarted: (startedId) => navigate(paths.game(startedId), { replace: true }),
    // The page „Ziele“ asks with a sheet before it gives a quest up.
    confirmAbandon: () => true,
  });
  useStoredDraft(runId, session);
  const readingPosition = useRef<number | null>(null);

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
  const page = tabs.find((tab) => tab.page === requested)?.page ?? "story";
  const Page = page === "story" ? null : PAGES[page];
  const turn = doc.game_state.story.current_turn_sequence;

  return (
    <main className="page-shell">
      <TopBar
        title={doc.game_run.name}
        subtitle={doc.game_run.status === "draft" ? t("library.status.draft") : t("play.turnBadge", { turn })}
      >
        <TextSizeButton />
        <AccountMenuButton />
      </TopBar>
      {Boolean(session.error) && <LoadState error={session.error} onRetry={refetch} fallbackKey="play.loadError" />}
      <StageTargetPicker.Provider value={SheetTargetPicker}>
        {Page ? (
          <Page runId={runId} doc={doc} session={session} />
        ) : (
          <Story runId={runId} doc={doc} session={session} positionRef={readingPosition} />
        )}
      </StageTargetPicker.Provider>
      {!keyboard && (
        <nav className="game-nav" aria-label={t("app.nav.game")}>
          {tabs.map(({ page: target, label, Icon }) => (
            <button
              key={target}
              type="button"
              aria-current={target === page ? "page" : undefined}
              // A page with unsaved changes asks first (ui/leave).
              onClick={() => target !== page && leave(() => navigate(paths.game(runId, target), { replace: true }))}
            >
              <Icon aria-hidden="true" />
              <span>{t(label)}</span>
            </button>
          ))}
        </nav>
      )}
    </main>
  );
}
