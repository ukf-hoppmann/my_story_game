import { useLoadRunQuery, useStartPlaythroughMutation, useWorldTrackingStatusQuery } from "../../api/apiSlice";
import { toQueryError } from "../../api/queryError";
import type { Goal, StoryTurn } from "../../api/types";
import { useGoalActions } from "../goals/useGoalActions";
import { justEndedQuest } from "../goals/questModel";
import { useNewMainQuest } from "../goals/useNewMainQuest";
import { allowedActions } from "./actionRules";
import { placeOpenPrompt, storyPassages, type Passage } from "./passages";
import { useActionDraft } from "./useActionDraft";
import { useAutoSceneImage } from "./useAutoSceneImage";
import { useReplay } from "./useReplay";
import { useRunningTurn } from "./useRunningTurn";

/** Playing one run: it is loaded, the prompt field is drafted and sent, the
 *  running turn is followed, and old turns are retold. `onStarted` gets the id
 *  of the run that `startGame` started; the screen leads there. `confirmAbandon`
 *  goes to `useGoalActions`. */
export function usePlaySession({
  runId,
  onStarted,
  confirmAbandon,
}: {
  runId: string;
  onStarted: (runId: string) => void;
  confirmAbandon?: (goal: Goal) => boolean;
}) {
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
  // Held here, so a running check and its result survive a change of the view.
  const goalActions = useGoalActions({ runId, revision: doc?.game_state.revision ?? 0, confirmAbandon });
  // Likewise a proposal, which the story and „Ziele“ share.
  const newQuest = useNewMainQuest({ runId, revision: doc?.game_state.revision ?? 0 });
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
  const { inputEmpty, offersContinue, canSubmit } = allowedActions({
    input: draft.input,
    turnRunning,
    isReplaying: replay.isSending,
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
  const retryFailed =
    canReplay && failed ? () => replay.start(failed.inputId, failed.text, 0) : undefined;

  const passages = doc ? storyPassages(doc.game_state.story) : [];
  const { continuation, separatePrompt } = placeOpenPrompt(passages, openPrompt);

  /** The retry of a failed continuation, which belongs to the last passage. */
  function retryContinuation(passage: Passage) {
    return continuation && passage === passages.at(-1) ? retryFailed : undefined;
  }

  /** `text` is `null` to let the story continue without an input. */
  async function submitNewTurn(text: string | null) {
    // The prompt moves into the story at once; a refused submission gives it back.
    draft.replace("");
    if (!(await running.submit(text))) {
      draft.setInput(text ?? "");
    }
  }

  /** Sends what the field holds, as a new turn or as the retelling. */
  async function submit() {
    if (!canSubmit) {
      return;
    }
    if (replay.target) {
      await replay.confirm(inputEmpty ? null : draft.input);
      return;
    }
    await submitNewTurn(inputEmpty ? null : draft.input);
  }

  /** Starts the game of a run that is still a draft. */
  async function startGame() {
    try {
      const active = await startPlaythrough(runId).unwrap();
      onStarted(active.game_run.id);
    } catch (error) {
      // startState.error already covers the mutation's own rejection; this
      // only still matters for a synchronous exception thrown before the
      // request was dispatched, which unwrap() never produces itself.
      if (!(error instanceof Object && "status" in error)) {
        toQueryError(error, "play.handleStartPlaythrough");
      }
    }
  }

  const questsOff = doc?.game_state.configuration.quests_enabled === false;
  const endedQuest =
    doc && !questsOff && !turnRunning
      ? justEndedQuest(doc.game_state.world.goals, doc.game_state.story.current_turn_sequence)
      : undefined;

  return {
    doc,
    isLoading,
    error,
    refetch,
    trackingOff: worldTracking?.enabled === false,
    draft,
    continuationOptions,
    openPrompt,
    turnRunning,
    submitError: running.submitError,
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
    startError: startState.error,
    isStarting: startState.isLoading,
  };
}
