import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  useLoadRunQuery,
  usePlayerInputQuery,
  useReplayInputMutation,
  useSubmitTurnMutation,
  useStartPlaythroughMutation,
  useWorldTrackingStatusQuery,
} from "../../api/apiSlice";
import { toQueryError } from "../../api/queryError";
import { Paragraphs } from "../../components/Paragraphs";
import { Button } from "../../components/Button/Button";
import { Chip } from "../../components/Chip/Chip";
import {
  ArrowRightIcon,
  BookIcon,
  ChevronDownIcon,
  ChevronsRightIcon,
  CompassIcon,
  GlobeIcon,
  RewindIcon,
  ScrollIcon,
  SlidersIcon,
  TargetIcon,
} from "../../icons";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import type { StoryTurn } from "../../api/types";
import { ChatBackgroundControls, ChatBackgroundLayer, DEFAULT_CHAT_OPACITY } from "./ChatBackground";
import { ChatFeed } from "./ChatFeed";
import { PassageBody } from "./PassageBody";
import { lastSection, storyPassages, type Passage, type PassageSection } from "./passages";
import { PromptEntry, type OpenPrompt } from "./PromptEntry";
import { SceneArt, SceneImageStatus, TurnImageButton } from "./SceneArt";
import { CharactersPanel, FactsPanel, GoalsPanel } from "./SidebarPanels";
import { StorySettings } from "./StorySettings";
import { useAutoSceneImage } from "./useAutoSceneImage";
import { WorldView } from "./World/WorldView";
import { activeFacts } from "./World/worldModel";
import "./Play.css";

type ViewMode = "text" | "chat";
const VIEW_MODE_KEY = "play.viewMode";

function loadViewMode(): ViewMode {
  try {
    return localStorage.getItem(VIEW_MODE_KEY) === "chat" ? "chat" : "text";
  } catch {
    return "text";
  }
}

function saveViewMode(mode: ViewMode) {
  try {
    localStorage.setItem(VIEW_MODE_KEY, mode);
  } catch {
    // Storage may be blocked; the choice then only lasts for this visit.
  }
}

const OPTIONS_HIDDEN_KEY = "play.continuationOptionsHidden";

function loadOptionsHidden(): boolean {
  try {
    return localStorage.getItem(OPTIONS_HIDDEN_KEY) === "true";
  } catch {
    return false;
  }
}

function saveOptionsHidden(hidden: boolean) {
  try {
    localStorage.setItem(OPTIONS_HIDDEN_KEY, String(hidden));
  } catch {
    // Storage may be blocked; the choice then only lasts for this visit.
  }
}

/** Recovery copy for the error codes the old PlayScreen specifically
 *  handled — a stale run or a concurrent-edit conflict both need a reload,
 *  not just "something went wrong". Consumed by `ErrorBanner`'s
 *  `knownCodes` prop. */
/** Recovery copy for the refusals of "Ab hier neu erzählen" (`ErrorBanner`'s `knownCodes`). */
const REPLAY_ERROR_KEYS: Record<string, string> = {
  not_a_run_member: "play.replay.errors.notAMember",
  input_not_found: "play.replay.errors.inputNotFound",
  run_not_active: "play.errors.runNotActive",
  rewind_multiplayer: "play.replay.errors.multiplayer",
  turn_in_progress: "play.errors.turnInProgress",
  revision_conflict: "play.errors.revisionConflict",
};

const TURN_ERROR_KEYS: Record<string, string> = {
  run_not_active: "play.errors.runNotActive",
  turn_in_progress: "play.errors.turnInProgress",
  revision_conflict: "play.errors.revisionConflict",
};

/** How often a running turn is asked for its status. */
const TURN_POLL_INTERVAL_MS = 2000;

type PlayTab = "story" | "world" | "chronicle" | "settings";

export function Play() {
  const { t } = useTranslation();
  const { runId = "" } = useParams<{ runId: string }>();
  const navigate = useNavigate();
  const [input, setInput] = useState("");
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const [activeTab, setActiveTab] = useState<PlayTab>("story");
  const [viewMode, setViewMode] = useState<ViewMode>(loadViewMode);
  const feedRef = useRef<HTMLDivElement>(null);
  // The story turn at the top of the flowing-text feed; undefined while the
  // feed sits at its end, where the newest picture belongs.
  const [visibleTurn, setVisibleTurn] = useState<number | undefined>(undefined);
  const [activeOption, setActiveOption] = useState<string | null>(null);
  // Folding the suggestions away leaves more room for the story; remembered.
  const [optionsHidden, setOptionsHidden] = useState(loadOptionsHidden);
  // The scene picture behind the chat and how much of the chat stays visible
  // over it. Deliberately not stored: a reload or leaving the page resets both.
  const [chatBackground, setChatBackground] = useState(false);
  const [chatOpacity, setChatOpacity] = useState(DEFAULT_CHAT_OPACITY);

  const { data: doc, isLoading, error, refetch } = useLoadRunQuery(runId, { skip: runId === "" });
  // Suggested next moves of the latest turn (TASK-034). The backend stores them
  // beside, not inside, the game state (TASK-073), so a reload still has them.
  const continuationOptions = doc?.continuation_options ?? [];
  const { data: worldTracking } = useWorldTrackingStatusQuery();
  const [submitTurn, submitState] = useSubmitTurnMutation();
  const [startPlaythrough, startState] = useStartPlaythroughMutation();
  const [replayInput, replayState] = useReplayInputMutation();
  const { createIfDue: createSceneImageIfDue, error: autoImageError } = useAutoSceneImage(runId);
  // The input "Ab hier neu erzählen" refills the prompt field for; `laterTurns` is 0 for a failed input.
  // A `null` text is a turn the story continued without an input.
  const [replayTarget, setReplayTarget] = useState<{
    inputId: string;
    text: string | null;
    laterTurns: number;
  } | null>(null);

  // The input whose turn runs in the background: the one just submitted, or
  // after a reload the run's pending `open_input`. It is polled until it is
  // done or failed; a failed `open_input` needs no polling.
  const [submittedId, setSubmittedId] = useState<string | null>(null);
  const [submittedText, setSubmittedText] = useState<string | null>(null);
  const [settledId, setSettledId] = useState<string | null>(null);
  const finishedInputId = useRef<string | null>(null);
  const openInput = doc?.open_input ?? null;
  const polledId = submittedId ?? (openInput?.status === "pending" ? openInput.input_id : null);
  const { currentData: polled } = usePlayerInputQuery(
    { runId, inputId: polledId ?? "" },
    {
      skip: polledId === null,
      pollingInterval: settledId === polledId ? 0 : TURN_POLL_INTERVAL_MS,
    },
  );

  useEffect(() => {
    if (!polled || polled.status === "pending") {
      return;
    }
    setSettledId(polled.input_id);
    if (polled.status === "done" && finishedInputId.current !== polled.input_id) {
      // Load the finished turn, and with it the run's new suggestions, once.
      finishedInputId.current = polled.input_id;
      refetch();
      if (polled.result) {
        void createSceneImageIfDue(polled.result.state.story.current_turn_sequence);
      }
    }
  }, [polled, refetch, createSceneImageIfDue]);

  // What the story shows after its last turn: the prompt being narrated, or
  // the failed one. A done input counts as running until the reloaded run
  // contains its turn.
  const turns = doc?.game_state.story.turns ?? [];
  const known = polled ?? (submittedId ? { text: submittedText, status: "pending" as const, error: null, input_id: submittedId } : openInput);
  let openPrompt: OpenPrompt | null = null;
  if (submitState.isLoading) {
    openPrompt = { text: submittedText, status: "pending", error: null };
  } else if (known && known.status !== "archived" && !turns.some((turn) => turn.input_id === known.input_id)) {
    openPrompt = {
      text: known.text,
      status: known.status === "failed" ? "failed" : "pending",
      error: known.status === "failed" ? known.error : null,
    };
  }
  const turnRunning = openPrompt?.status === "pending";
  const inputEmpty = input.trim().length === 0;
  // Without an own text the button beside the field lets the story continue.
  const offersContinue = inputEmpty && !replayTarget;
  // Only the retelling of a turn that had an input needs a text.
  const canSubmit =
    !turnRunning && !replayState.isLoading && (offersContinue || !inputEmpty || replayTarget?.text === null);
  // Replaying rewinds the run, which only a single player may do (the backend refuses otherwise).
  const canReplay = doc?.game_run.members.length === 1 && !turnRunning;

  /** `onLine`: the quiet variant on the line below a text that was continued. */
  function replayButton(inputId: string, text: string | null, laterTurns: number, onLine = false) {
    if (!canReplay) {
      return null;
    }
    const label = onLine ? t("play.replay.sectionAbove") : t("play.replay.button");
    return (
      <button
        type="button"
        className={onLine ? "passage-line-replay" : "play-replay-icon"}
        title={label}
        aria-label={label}
        onClick={() => {
          replayState.reset();
          setReplayTarget({ inputId, text, laterTurns });
          setInput(text ?? "");
          setActiveOption(null);
          inputRef.current?.focus();
        }}
      >
        <RewindIcon aria-hidden="true" />
      </button>
    );
  }

  function turnReplayButton(turn: StoryTurn, onLine = false) {
    const later = turns.filter((other) => other.sequence > turn.sequence).length;
    return replayButton(turn.input_id ?? turn.id, turn.player_input, later, onLine);
  }

  function handleCancelReplay() {
    replayState.reset();
    setReplayTarget(null);
    setInput("");
  }

  async function handleConfirmReplay(target: { inputId: string }, text: string | null) {
    const result = await replayInput({
      runId,
      inputId: target.inputId,
      payload: { player_input: text },
    });
    if ("error" in result) {
      // The run may have changed under us (e.g. a revision conflict); show it as it is now.
      refetch();
      return;
    }
    // Follow the returned input like a new background turn.
    setSubmittedText(text);
    setSubmittedId(result.data.input_id);
    setSettledId(null);
    finishedInputId.current = null;
    setInput("");
    setReplayTarget(null);
  }

  // A failed input has no turn: replaying it only reopens or replaces it.
  const failedReplayButton =
    openPrompt?.status === "failed" && known?.status === "failed"
      ? replayButton(known.input_id, known.text, 0)
      : null;

  const passages = doc ? storyPassages(doc.game_state.story) : [];
  // A turn without input belongs to the box it continues, also while it runs or after it failed.
  const lastPassage = passages[passages.length - 1];
  const continuation = lastPassage && openPrompt?.text === null ? openPrompt : null;
  const separatePrompt = continuation ? null : openPrompt;

  /** The buttons below a box; they belong to its newest text. */
  function passageActions(passage: Passage) {
    const { sequence, turn } = lastSection(passage);
    const failed = passage === lastPassage && continuation ? failedReplayButton : null;
    return (
      <div className="play-turn-actions">
        <TurnImageButton runId={runId} turn={sequence} />
        {failed ?? (turn && turnReplayButton(turn))}
      </div>
    );
  }

  /** The opening has no turn, so it cannot be retold. */
  function lineReplayButton({ turn }: PassageSection) {
    return turn && turnReplayButton(turn, true);
  }

  // Grow the field with its content; the CSS max-height caps it and lets the
  // rest scroll. Reset first so the field also shrinks again.
  useLayoutEffect(() => {
    const field = inputRef.current;
    if (!field) {
      return;
    }
    field.style.height = "auto";
    field.style.height = `${field.scrollHeight}px`;
  }, [input, doc]);

  // Like a chat: land on the newest turn on load, on a new turn and on a switch.
  const turnCount = doc?.game_state.story.turns.length;
  const hasFeed = doc?.game_run.status === "active";
  useLayoutEffect(() => {
    const feed = feedRef.current;
    if (feed) {
      feed.scrollTop = feed.scrollHeight;
    }
    setVisibleTurn(undefined);
  }, [turnCount, hasFeed, viewMode, activeTab, openPrompt?.status]);

  function handleFeedScroll() {
    const feed = feedRef.current;
    if (!feed) {
      return;
    }
    if (feed.scrollTop + feed.clientHeight >= feed.scrollHeight - 4) {
      setVisibleTurn(undefined);
      return;
    }
    const lineY = feed.getBoundingClientRect().top + 40;
    let current = 0;
    for (const element of feed.querySelectorAll<HTMLElement>("[data-turn]")) {
      if (element.getBoundingClientRect().top > lineY) {
        break;
      }
      current = Number(element.dataset.turn);
    }
    setVisibleTurn(current);
  }

  function handleToggleViewMode() {
    const next: ViewMode = viewMode === "text" ? "chat" : "text";
    setViewMode(next);
    saveViewMode(next);
  }

  /** `text` is `null` to let the story continue without an input. */
  async function submitNewTurn(text: string | null) {
    // The prompt moves into the story at once; a refused submission gives it back.
    setSubmittedText(text);
    setInput("");
    setActiveOption(null);
    const result = await submitTurn({ runId, payload: { player_input: text } });
    if ("error" in result) {
      setInput(text ?? "");
      return;
    }
    setSubmittedId(result.data.input_id);
  }

  async function handleSubmitTurn() {
    if (!canSubmit) {
      return;
    }
    if (replayTarget) {
      await handleConfirmReplay(replayTarget, inputEmpty ? null : input);
      return;
    }
    await submitNewTurn(inputEmpty ? null : input);
  }

  function actionLabel() {
    if (turnRunning || replayState.isLoading) {
      return t("play.submitting");
    }
    if (replayTarget) {
      return t("play.replay.confirm");
    }
    return offersContinue ? t("play.continue") : t("play.submitTurn");
  }

  function handleInputChange(value: string) {
    setInput(value);
    if (value !== activeOption) {
      setActiveOption(null);
    }
  }

  function handleOptionClick(option: string) {
    if (option === activeOption) {
      handleSubmitTurn();
      return;
    }
    setInput(option);
    setActiveOption(option);
  }

  function handleToggleOptions() {
    setOptionsHidden(!optionsHidden);
    saveOptionsHidden(!optionsHidden);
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

        <nav className="play-nav">
          <div
            className={`play-nav-item${activeTab === "story" ? " play-nav-item--active" : ""}`}
            onClick={() => setActiveTab("story")}
            role="button"
            tabIndex={0}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                setActiveTab("story");
              }
            }}
          >
            <BookIcon />
            {t("play.nav.story")}
          </div>
          <div
            className={`play-nav-item${activeTab === "world" ? " play-nav-item--active" : ""}`}
            onClick={() => setActiveTab("world")}
            role="button"
            tabIndex={0}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                setActiveTab("world");
              }
            }}
          >
            <GlobeIcon />
            {t("play.nav.world")}
          </div>
          <div className="play-nav-item">
            <TargetIcon />
            {t("play.nav.goals")}
          </div>
          <div
            className={`play-nav-item${activeTab === "chronicle" ? " play-nav-item--active" : ""}`}
            onClick={() => setActiveTab("chronicle")}
            role="button"
            tabIndex={0}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                setActiveTab("chronicle");
              }
            }}
          >
            <ScrollIcon />
            {t("play.nav.chronicle")}
          </div>
          {doc?.game_run.status === "active" && (
            <div
              className={`play-nav-item${activeTab === "settings" ? " play-nav-item--active" : ""}`}
              onClick={() => setActiveTab("settings")}
              role="button"
              tabIndex={0}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  setActiveTab("settings");
                }
              }}
            >
              <SlidersIcon />
              {t("play.nav.settings")}
            </div>
          )}
        </nav>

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
              <div className="play-story-feed" ref={feedRef} onScroll={handleFeedScroll}>
                {passages.map((passage) => (
                  <div className="play-turn" data-turn={passage.sections[0].sequence} key={passage.sections[0].sequence}>
                    {passage.input !== null && (
                      <p className="play-turn-input">{t("play.turnInputPrefix", { input: passage.input })}</p>
                    )}
                    <PassageBody
                      passage={passage}
                      open={passage === lastPassage ? continuation : null}
                      lineAction={lineReplayButton}
                    />
                    {passageActions(passage)}
                  </div>
                ))}
                {separatePrompt && <PromptEntry prompt={separatePrompt} variant="text" actions={failedReplayButton} />}
              </div>
            )}

            {activeTab === "story" && viewMode === "chat" && (
              <>
                <div
                  className={`play-chat-stage${chatBackground ? " play-chat-stage--background" : ""}`}
                  style={{ "--chat-opacity": chatOpacity / 100 } as CSSProperties}
                >
                  {chatBackground && <ChatBackgroundLayer runId={runId} turn={visibleTurn} />}
                  <div className="play-story-feed play-chat" ref={feedRef} onScroll={handleFeedScroll}>
                    <ChatFeed
                      runId={runId}
                      passages={passages}
                      name={doc.game_run.name}
                      continuation={continuation}
                      actions={passageActions}
                      lineAction={lineReplayButton}
                      tail={
                        separatePrompt && (
                          <PromptEntry prompt={separatePrompt} variant="chat" actions={failedReplayButton} />
                        )
                      }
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

            {submitState.error && (
              <p className="play-error-banner">
                <ErrorBanner
                  error={submitState.error}
                  knownCodes={TURN_ERROR_KEYS}
                  fallbackKey="play.errors.generic"
                  bare
                />
              </p>
            )}

            {continuationOptions.length > 0 && !turnRunning && (
              <div className="play-continuation">
                <Button
                  variant="ghost"
                  className="play-continuation-toggle"
                  aria-expanded={!optionsHidden}
                  icon={<ChevronDownIcon aria-hidden="true" />}
                  onClick={handleToggleOptions}
                >
                  {t("play.continuationToggle", { count: continuationOptions.length })}
                </Button>
                {!optionsHidden && (
                  <div className="play-continuation-chips">
                    {continuationOptions.map((option) => (
                      <Chip key={option} selected={option === activeOption} onClick={() => handleOptionClick(option)}>
                        {option}
                      </Chip>
                    ))}
                  </div>
                )}
              </div>
            )}

            {replayTarget && (
              <div className="play-replay-note" role="note">
                <span>
                  {t("play.replay.title")}
                  {replayTarget.laterTurns > 0 && ` – ${t("play.replay.laterTurns", { count: replayTarget.laterTurns })}`}
                </span>
                <Button variant="ghost" onClick={handleCancelReplay}>
                  {t("common.cancel")}
                </Button>
              </div>
            )}

            {Boolean(replayState.error) && replayTarget && (
              <p className="play-error-banner" role="alert">
                <ErrorBanner
                  error={replayState.error}
                  knownCodes={REPLAY_ERROR_KEYS}
                  fallbackKey="play.replay.errors.generic"
                  bare
                />
              </p>
            )}

            <div className="play-action-row">
              <label className="play-action-input">
                <textarea
                  ref={inputRef}
                  rows={1}
                  placeholder={t("play.actionPlaceholder")}
                  value={input}
                  disabled={turnRunning}
                  onChange={(event) => handleInputChange(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      // An empty field needs a click, so no turn starts by accident.
                      if (!inputEmpty) {
                        handleSubmitTurn();
                      }
                    }
                  }}
                />
              </label>
              <Button
                className="play-action-button"
                variant={offersContinue ? "ghost" : "primary"}
                icon={offersContinue ? <ChevronsRightIcon /> : <ArrowRightIcon />}
                disabled={!canSubmit}
                onClick={handleSubmitTurn}
              >
                {actionLabel()}
              </Button>
            </div>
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
