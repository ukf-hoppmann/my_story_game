import { useState } from "react";
import { useReplayInputMutation } from "../../api/apiSlice";

/** The input "Ab hier neu erzählen" refills the prompt field for; `laterTurns`
 *  is 0 for a failed input. A `null` text is a turn the story continued
 *  without an input. */
export interface ReplayTarget {
  inputId: string;
  text: string | null;
  laterTurns: number;
}

/** "Ab hier neu erzählen": remembers the input, cancels, and sends it.
 *  `onStart` puts its text into the field, `onDone` empties the field after a
 *  cancel or an accepted retelling, `follow` watches the new turn. */
export function useReplay({
  runId,
  refetch,
  follow,
  onStart,
  onDone,
}: {
  runId: string;
  refetch: () => void;
  follow: (inputId: string, text: string | null) => void;
  onStart: (text: string | null) => void;
  onDone: () => void;
}) {
  const [replayInput, state] = useReplayInputMutation();
  const [target, setTarget] = useState<ReplayTarget | null>(null);

  function start(inputId: string, text: string | null, laterTurns: number) {
    state.reset();
    setTarget({ inputId, text, laterTurns });
    onStart(text);
  }

  function cancel() {
    state.reset();
    setTarget(null);
    onDone();
  }

  async function confirm(text: string | null) {
    if (!target) {
      return;
    }
    const result = await replayInput({ runId, inputId: target.inputId, payload: { player_input: text } });
    if ("error" in result) {
      // The run may have changed under us (e.g. a revision conflict); show it as it is now.
      refetch();
      return;
    }
    // Follow the returned input like a new background turn.
    follow(result.data.input_id, text);
    onDone();
    setTarget(null);
  }

  return { target, error: state.error, isSending: state.isLoading, start, cancel, confirm };
}
