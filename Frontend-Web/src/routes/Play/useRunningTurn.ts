import { useEffect, useRef, useState } from "react";
import { apiSlice, usePlayerInputQuery, useSubmitTurnMutation } from "../../api/apiSlice";
import type { PlayerInputSummary, StoryTurn } from "../../api/types";
import type { OpenPrompt } from "./PromptEntry";

/** How often a running turn is asked for its status. */
const TURN_POLL_INTERVAL_MS = 2000;

/** The input whose turn runs in the background: the one just submitted or
 *  handed over by `follow`, or after a reload the run's pending `open_input`.
 *  It is polled until it is done or failed; a failed `open_input` needs no
 *  polling. A done turn reloads the run (`refetch`) and is reported to
 *  `onFinished`, both once. */
export function useRunningTurn({
  runId,
  openInput,
  turns,
  refetch,
  onFinished,
}: {
  runId: string;
  openInput: PlayerInputSummary | null;
  turns: StoryTurn[];
  refetch: () => void;
  onFinished: (turnSequence: number) => unknown;
}) {
  const [submitTurn, submitState] = useSubmitTurnMutation();
  const [submittedId, setSubmittedId] = useState<string | null>(null);
  const [submittedText, setSubmittedText] = useState<string | null>(null);
  const finishedInputId = useRef<string | null>(null);
  const polledId = submittedId ?? (openInput?.status === "pending" ? openInput.input_id : null);
  const args = { runId, inputId: polledId ?? "" };
  const skip = polledId === null;
  // What is known about the input decides whether to keep asking.
  const { currentData: stored } = apiSlice.endpoints.playerInput.useQueryState(args, { skip });
  const settled = stored !== undefined && stored.status !== "pending";
  const { currentData: polled } = usePlayerInputQuery(args, {
    skip,
    pollingInterval: settled ? 0 : TURN_POLL_INTERVAL_MS,
  });

  useEffect(() => {
    if (polled?.status === "done" && finishedInputId.current !== polled.input_id) {
      // Load the finished turn, and with it the run's new suggestions, once.
      finishedInputId.current = polled.input_id;
      refetch();
      if (polled.result) {
        void onFinished(polled.result.state.story.current_turn_sequence);
      }
    }
  }, [polled, refetch, onFinished]);

  // What the story shows after its last turn: the prompt being narrated, or
  // the failed one. A done input counts as running until the reloaded run
  // contains its turn.
  const known =
    polled ?? (submittedId ? { text: submittedText, status: "pending" as const, error: null, input_id: submittedId } : openInput);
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

  /** Follows the input with this id like a turn just submitted. */
  function follow(inputId: string, text: string | null) {
    setSubmittedText(text);
    setSubmittedId(inputId);
    finishedInputId.current = null;
  }

  /** `text` is `null` to let the story continue without an input. Resolves to
   *  `false` when the submission is refused. */
  async function submit(text: string | null): Promise<boolean> {
    setSubmittedText(text);
    const result = await submitTurn({ runId, payload: { player_input: text } });
    if ("error" in result) {
      return false;
    }
    setSubmittedId(result.data.input_id);
    return true;
  }

  return {
    openPrompt,
    turnRunning: openPrompt?.status === "pending",
    /** The open prompt's input once it has failed. */
    failedInput:
      openPrompt?.status === "failed" && known?.status === "failed"
        ? { inputId: known.input_id, text: known.text }
        : null,
    isSubmitting: submitState.isLoading,
    submitError: submitState.error,
    submit,
    follow,
  };
}
