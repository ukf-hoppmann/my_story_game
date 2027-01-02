import { useState, type CSSProperties } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../../components/Button/Button";
import { ArrowRightIcon, CompassIcon } from "../../icons";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import type { Passage, PassageSection } from "../../features/play/passages";
import { usePlaySession } from "../../features/play/usePlaySession";
import { useReadingWindow } from "../../features/play/useReadingWindow";
import { activeFacts } from "../../features/world/worldModel";
import { useStoredChoice } from "../../utils/useStoredChoice";
import { ActionArea } from "./ActionArea";
import { ChatBackgroundControls, ChatBackgroundLayer, DEFAULT_CHAT_OPACITY } from "./ChatBackground";
import { ChatFeed } from "./ChatFeed";
import { GoalsView } from "./Goals/GoalsView";
import { QuestEndCard } from "./newQuest/QuestEndCard";
import { Chronicle } from "./Chronicle";
import { PlayNav, type PlayTab } from "./PlayNav";
import { PromptEntry } from "./PromptEntry";
import { SceneArt, SceneImageStatus } from "./SceneArt";
import { LineReplayButton, PassageActions, ReplayButton } from "./TurnActions";
import { CharactersPanel, FactsPanel, GoalsPanel } from "./SidebarPanels";
import { StorySettings } from "./StorySettings";
import { TextFeed } from "./TextFeed";
import { WorldView } from "./World/WorldView";
import "./Play.css";

type ViewMode = "text" | "chat";
const VIEW_MODE_KEY = "play.viewMode";
const OPTIONS_HIDDEN_KEY = "play.continuationOptionsHidden";

const readViewMode = (stored: string | null): ViewMode => (stored === "chat" ? "chat" : "text");
const readOptionsHidden = (stored: string | null) => stored === "true";

export function Play() {
  const { t } = useTranslation();
  const { runId = "" } = useParams<{ runId: string }>();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<PlayTab>("story");
  const [viewMode, setViewMode] = useStoredChoice(VIEW_MODE_KEY, readViewMode);
  // Folding the suggestions away leaves more room for the story; remembered.
  const [optionsHidden, setOptionsHidden] = useStoredChoice(OPTIONS_HIDDEN_KEY, readOptionsHidden);
  // The scene picture behind the chat and how much of the chat stays visible
  // over it. Deliberately not stored: a reload or leaving the page resets both.
  const [chatBackground, setChatBackground] = useState(false);
  const [chatOpacity, setChatOpacity] = useState(DEFAULT_CHAT_OPACITY);

  const {
    doc,
    isLoading,
    error,
    refetch,
    trackingOff,
    draft,
    continuationOptions,
    openPrompt,
    turnRunning,
    submitError,
    submit,
    inputEmpty,
    offersContinue,
    canSubmit,
    replay,
    replayTurn,
    retryFailed,
    retryContinuation,
    passages,
    continuation,
    separatePrompt,
    questsOff,
    endedQuest,
    goalActions,
    newQuest,
    autoImageError,
    startGame,
    startError,
    isStarting,
  } = usePlaySession({ runId, onStarted: (startedId) => navigate(`/stories/${startedId}`) });

  const failedReplayButton = retryFailed ? <ReplayButton onClick={retryFailed} /> : null;

  const passageActions = (passage: Passage) => (
    <PassageActions
      runId={runId}
      passage={passage}
      replayTurn={replayTurn}
      retryFailed={retryContinuation(passage)}
    />
  );
  const lineAction = (section: PassageSection) => (
    <LineReplayButton section={section} replayTurn={replayTurn} />
  );

  // Like a chat: land on the newest turn on load, on a new turn and on a switch.
  const turnCount = doc?.game_state.story.turns.length;
  const hasFeed = doc?.game_run.status === "active";
  const { feedRef, visibleTurn, onScroll } = useReadingWindow(
    [turnCount, hasFeed, viewMode, activeTab, openPrompt?.status].join("|"),
  );

  function handleToggleViewMode() {
    setViewMode(viewMode === "text" ? "chat" : "text");
  }

  function handleToggleOptions() {
    setOptionsHidden(!optionsHidden);
  }

  // A game without quests has no page „Ziele“; the story takes its place.
  if (questsOff && activeTab === "goals") {
    setActiveTab("story");
  }
  const questEndCard = endedQuest && (
    <QuestEndCard goal={endedQuest} trackingOff={trackingOff} controller={newQuest} />
  );
  // „Welt“ and „Ziele“ take the whole stage; the sidebar would only repeat them.
  const showWorld = activeTab === "world";
  const showGoals = activeTab === "goals";
  const fullPage = showWorld || showGoals;
  // Only a running game has settings to change; they take the whole stage too.
  const showSettings = activeTab === "settings" && doc?.game_run.status === "active";

  return (
    <div className={`play-shell${fullPage || showSettings ? " play-shell--world" : ""}`}>
      <aside className="play-rail">
        <div className="play-brand">
          <CompassIcon />
          <span className="play-brand-name">{doc?.game_run.name ?? t("play.brandFallback")}</span>
        </div>

        <PlayNav
          activeTab={activeTab}
          onSelect={setActiveTab}
          showSettings={doc?.game_run.status === "active"}
          showGoals={!questsOff}
        />

        <div className="play-rail-foot">{t("play.railQuote")}</div>
      </aside>

      <main className={`play-stage${showSettings ? " play-stage--settings" : ""}`}>
        {isLoading && <p className="play-status">{t("play.loading")}</p>}

        {error && (
          <div className="play-error-banner">
            <span>
              <ErrorBanner error={error} fallbackKey="play.loadError" bare />
            </span>
            <Button variant="ghost" onClick={() => refetch()}>
              {t("common.retry")}
            </Button>
          </div>
        )}

        {doc && showWorld && (
          <WorldView
            world={doc.game_state.world}
            currentTurn={doc.game_state.story.current_turn_sequence}
            trackingOff={trackingOff}
            editing={{ runId, revision: doc.game_state.revision, turnRunning, onConflict: refetch }}
          />
        )}

        {doc && showGoals && (
          <GoalsView
            goals={doc.game_state.world.goals}
            trackingOff={trackingOff}
            turnRunning={turnRunning}
            actions={goalActions}
            newQuest={newQuest}
          />
        )}

        {doc && !fullPage && doc.game_run.status !== "active" && (
          <div className="play-draft-banner">
            <p>{t("play.draftBanner")}</p>
            <ErrorBanner error={startError} fallbackKey="play.startError" className="play-status" />
            <Button
              icon={<ArrowRightIcon />}
              disabled={isStarting}
              onClick={startGame}
            >
              {isStarting ? t("play.starting") : t("play.startGame")}
            </Button>
          </div>
        )}

        {doc && showSettings && (
          <StorySettings
            runId={runId}
            state={doc.game_state}
            turnRunning={turnRunning}
            onConflict={refetch}
          />
        )}

        {doc && !fullPage && !showSettings && doc.game_run.status === "active" && (
          <>
            <div className="play-scene-header">
              <h1>{doc.game_run.name}</h1>
              <div className="play-scene-header-actions">
                {viewMode === "chat" && activeTab === "story" && (
                  <ChatBackgroundControls
                    runId={runId}
                    active={chatBackground}
                    opacity={chatOpacity}
                    onActiveChange={setChatBackground}
                    onOpacityChange={setChatOpacity}
                  />
                )}
                <Button variant="ghost" aria-pressed={viewMode === "chat"} onClick={handleToggleViewMode}>
                  {viewMode === "chat" ? t("play.viewMode.toText") : t("play.viewMode.toChat")}
                </Button>
                <span className="play-turn-badge">
                  {t("play.turnBadge", { turn: doc.game_state.story.current_turn_sequence })}
                </span>
              </div>
            </div>

            {viewMode === "text" && (
              <SceneArt runId={runId} name={doc.game_run.name} turn={visibleTurn} />
            )}

            {activeTab === "story" && viewMode === "text" && (
              <TextFeed
                passages={passages}
                feedRef={feedRef}
                onScroll={onScroll}
                continuation={continuation}
                actions={passageActions}
                lineAction={lineAction}
                tail={
                  <>
                    {questEndCard}
                    {separatePrompt && (
                      <PromptEntry prompt={separatePrompt} variant="text" actions={failedReplayButton} />
                    )}
                  </>
                }
              />
            )}

            {activeTab === "story" && viewMode === "chat" && (
              <>
                <div
                  className={`play-chat-stage${chatBackground ? " play-chat-stage--background" : ""}`}
                  style={{ "--chat-opacity": chatOpacity / 100 } as CSSProperties}
                >
                  {chatBackground && <ChatBackgroundLayer runId={runId} turn={visibleTurn} />}
                  <div className="play-story-feed play-chat" ref={feedRef} onScroll={onScroll}>
                    <ChatFeed
                      runId={runId}
                      passages={passages}
                      name={doc.game_run.name}
                      continuation={continuation}
                      actions={passageActions}
                      lineAction={lineAction}
                      tail={
                        <>
                          {questEndCard}
                          {separatePrompt && (
                            <PromptEntry prompt={separatePrompt} variant="chat" actions={failedReplayButton} />
                          )}
                        </>
                      }
                    />
                  </div>
                </div>
                <SceneImageStatus runId={runId} />
              </>
            )}

            {activeTab === "chronicle" && (
              <Chronicle summaries={doc.game_state.story.summaries} feedRef={feedRef} />
            )}

            <ErrorBanner
              error={autoImageError}
              fallbackKey="play.sceneImage.createError"
              className="scene-art-error"
            />

            <ActionArea
              input={draft.input}
              inputRef={draft.inputRef}
              onInputChange={draft.type}
              turnRunning={turnRunning}
              inputEmpty={inputEmpty}
              offersContinue={offersContinue}
              canSubmit={canSubmit}
              onSubmit={submit}
              submitError={submitError}
              options={continuationOptions}
              optionsHidden={optionsHidden}
              activeOption={draft.activeOption}
              onToggleOptions={handleToggleOptions}
              onPickOption={draft.pick}
              replayTarget={replay.target}
              replayError={replay.error}
              isReplaying={replay.isSending}
              onCancelReplay={replay.cancel}
            />
          </>
        )}
      </main>

      {!fullPage && !showSettings && (
        <aside className="play-sidebar">
          {doc ? (
            <>
              {trackingOff && (
                <p className="play-sidebar-note" role="note">
                  {t("play.worldTrackingOff")}
                </p>
              )}
              {!questsOff && <GoalsPanel goals={doc.game_state.world.goals} />}
              <FactsPanel facts={activeFacts(doc.game_state.world)} />
              <CharactersPanel entities={doc.game_state.world.entities.filter((entity) => entity.inactive_at == null)} />
            </>
          ) : (
            <p className="play-sidebar-note">{t("play.sidebarNote")}</p>
          )}
        </aside>
      )}
    </div>
  );
}
