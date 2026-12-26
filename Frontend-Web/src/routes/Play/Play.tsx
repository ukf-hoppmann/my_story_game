import { useState, type CSSProperties } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  useLoadRunQuery,
  useStartPlaythroughMutation,
  useWorldTrackingStatusQuery,
} from "../../api/apiSlice";
import { toQueryError } from "../../api/queryError";
import { Paragraphs } from "../../components/Paragraphs";
import { Button } from "../../components/Button/Button";
import {
  ArrowRightIcon,
  CompassIcon,
} from "../../icons";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import type { StoryTurn } from "../../api/types";
import { ActionArea } from "./ActionArea";
import { allowedActions } from "./actionRules";
import { ChatBackgroundControls, ChatBackgroundLayer, DEFAULT_CHAT_OPACITY } from "./ChatBackground";
import { ChatFeed } from "./ChatFeed";
import { PlayNav, type PlayTab } from "./PlayNav";
import { PromptEntry } from "./PromptEntry";
import { SceneArt, SceneImageStatus, TurnImageButton } from "./SceneArt";
import { ReplayButton, TurnActions } from "./TurnActions";
import { useReplay } from "./useReplay";
import { useReadingWindow } from "./useReadingWindow";
import { CharactersPanel, FactsPanel, GoalsPanel } from "./SidebarPanels";
import { StorySettings } from "./StorySettings";
import { useActionDraft } from "./useActionDraft";
import { useAutoSceneImage } from "./useAutoSceneImage";
import { useRunningTurn } from "./useRunningTurn";
import { WorldView } from "./World/WorldView";
import { activeFacts } from "./World/worldModel";
import { useStoredChoice } from "../../utils/useStoredChoice";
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

  const { data: doc, isLoading, error, refetch } = useLoadRunQuery(runId, { skip: runId === "" });
  // Suggested next moves of the latest turn (TASK-034). The backend stores them
  // beside, not inside, the game state (TASK-073), so a reload still has them.
  const continuationOptions = doc?.continuation_options ?? [];
  const draft = useActionDraft(doc);
  const { data: worldTracking } = useWorldTrackingStatusQuery();
  const [startPlaythrough, startState] = useStartPlaythroughMutation();
  const { createIfDue: createSceneImageIfDue, error: autoImageError } = useAutoSceneImage(runId);
  const turns = doc?.game_state.story.turns ?? [];
  const running = useRunningTurn({
    runId,
    openInput: doc?.open_input ?? null,
    turns,
    refetch,
    onFinished: createSceneImageIfDue,
  });
  const { openPrompt, turnRunning } = running;
  const replay = useReplay({
    runId,
    refetch,
    follow: running.follow,
    onStart: (text) => {
      draft.replace(text ?? "");
      draft.inputRef.current?.focus();
    },
    onDone: () => draft.setInput(""),
  });
  const { inputEmpty, canSubmit, canContinue } = allowedActions({
    input: draft.input,
    turnRunning,
    isReplaying: replay.isSending,
    isSubmitting: running.isSubmitting,
    replayText: replay.target?.text,
  });
  // Replaying rewinds the run, which only a single player may do (the backend refuses otherwise).
  const canReplay = doc?.game_run.members.length === 1 && !turnRunning;

  function replayTurn(turn: StoryTurn) {
    if (!canReplay) {
      return undefined;
    }
    const later = turns.filter((other) => other.sequence > turn.sequence).length;
    return () => replay.start(turn.input_id ?? turn.id, turn.player_input, later);
  }

  // A failed input has no turn: replaying it only reopens or replaces it.
  const failed = running.failedInput;
  const failedReplayButton =
    canReplay && failed ? <ReplayButton onClick={() => replay.start(failed.inputId, failed.text, 0)} /> : null;

  // Like a chat: land on the newest turn on load, on a new turn and on a switch.
  const turnCount = doc?.game_state.story.turns.length;
  const hasFeed = doc?.game_run.status === "active";
  const { feedRef, visibleTurn, onScroll } = useReadingWindow(
    [turnCount, hasFeed, viewMode, activeTab, openPrompt?.status].join("|"),
  );

  function handleToggleViewMode() {
    setViewMode(viewMode === "text" ? "chat" : "text");
  }

  /** `text` is `null` to let the story continue without an input. */
  async function submitNewTurn(text: string | null) {
    // The prompt moves into the story at once; a refused submission gives it back.
    draft.replace("");
    if (!(await running.submit(text))) {
      draft.setInput(text ?? "");
    }
  }

  async function handleSubmitTurn() {
    if (!canSubmit) {
      return;
    }
    if (replay.target) {
      await replay.confirm(inputEmpty ? null : draft.input);
      return;
    }
    await submitNewTurn(draft.input);
  }

  async function handleContinue() {
    if (canContinue) {
      await submitNewTurn(null);
    }
  }

  function handleToggleOptions() {
    setOptionsHidden(!optionsHidden);
  }

  async function handleStartPlaythrough() {
    try {
      const active = await startPlaythrough(runId).unwrap();
      navigate(`/stories/${active.game_run.id}`);
    } catch (error) {
      // startState.error below already covers the mutation's own rejection;
      // this only still matters for a synchronous exception thrown before
      // the request was dispatched, which unwrap() never produces itself.
      if (!(error instanceof Object && "status" in error)) {
        toQueryError(error, "play.handleStartPlaythrough");
      }
    }
  }

  // The Welt tab takes the whole stage; the sidebar would only repeat it.
  const showWorld = activeTab === "world";
  // Only a running game has settings to change; they take the whole stage too.
  const showSettings = activeTab === "settings" && doc?.game_run.status === "active";

  return (
    <div className={`play-shell${showWorld || showSettings ? " play-shell--world" : ""}`}>
      <aside className="play-rail">
        <div className="play-brand">
          <CompassIcon />
          <span className="play-brand-name">{doc?.game_run.name ?? t("play.brandFallback")}</span>
        </div>

        <PlayNav
          activeTab={activeTab}
          onSelect={setActiveTab}
          showSettings={doc?.game_run.status === "active"}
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
            trackingOff={worldTracking?.enabled === false}
            editing={{ runId, revision: doc.game_state.revision, turnRunning, onConflict: refetch }}
          />
        )}

        {doc && !showWorld && doc.game_run.status !== "active" && (
          <div className="play-draft-banner">
            <p>{t("play.draftBanner")}</p>
            <ErrorBanner error={startState.error} fallbackKey="play.startError" className="play-status" />
            <Button
              icon={<ArrowRightIcon />}
              disabled={startState.isLoading}
              onClick={handleStartPlaythrough}
            >
              {startState.isLoading ? t("play.starting") : t("play.startGame")}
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

        {doc && !showWorld && !showSettings && doc.game_run.status === "active" && (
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
              <div className="play-story-feed" ref={feedRef} onScroll={onScroll}>
                {doc.game_state.story.initialization && (
                  <div className="play-turn" data-turn={0}>
                    <Paragraphs text={doc.game_state.story.initialization.narration} />
                    <div className="play-turn-actions">
                      <TurnImageButton runId={runId} turn={0} />
                    </div>
                  </div>
                )}
                {doc.game_state.story.turns.map((turn) => (
                  <div className="play-turn" data-turn={turn.sequence} key={turn.id}>
                    {turn.player_input !== null && (
                      <p className="play-turn-input">{t("play.turnInputPrefix", { input: turn.player_input })}</p>
                    )}
                    <Paragraphs text={turn.narration} />
                    <TurnActions runId={runId} turn={turn.sequence} onReplay={replayTurn(turn)} />
                  </div>
                ))}
                {openPrompt && <PromptEntry prompt={openPrompt} variant="text" actions={failedReplayButton} />}
              </div>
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
                      story={doc.game_state.story}
                      name={doc.game_run.name}
                      turnActions={(turn) => (
                        <TurnActions runId={runId} turn={turn.sequence} onReplay={replayTurn(turn)} />
                      )}
                      tail={openPrompt && <PromptEntry prompt={openPrompt} variant="chat" actions={failedReplayButton} />}
                    />
                  </div>
                </div>
                <SceneImageStatus runId={runId} />
              </>
            )}

            {activeTab === "chronicle" && (
              <div className="play-story-feed play-chronicle" ref={feedRef}>
                {doc.game_state.story.summaries.length === 0 ? (
                  <p className="play-status">{t("play.chronicle.empty")}</p>
                ) : (
                  doc.game_state.story.summaries.map((segment) => (
                    <div className="play-turn" key={segment.through_sequence}>
                      <Paragraphs text={segment.text} />
                    </div>
                  ))
                )}
              </div>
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
              canSubmit={canSubmit}
              canContinue={canContinue}
              onSubmit={handleSubmitTurn}
              onContinue={handleContinue}
              submitError={running.submitError}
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

      {!showWorld && !showSettings && (
        <aside className="play-sidebar">
          {doc ? (
            <>
              {worldTracking?.enabled === false && (
                <p className="play-sidebar-note" role="note">
                  {t("play.worldTrackingOff")}
                </p>
              )}
              <GoalsPanel goals={doc.game_state.world.goals} />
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
