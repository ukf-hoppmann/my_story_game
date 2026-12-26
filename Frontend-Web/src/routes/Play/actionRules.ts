/** What the prompt field currently allows. `replayText` is the stored text of
 *  the input being retold: `undefined` without one, `null` for a turn without
 *  input, which alone may be sent with an empty field. */
export function allowedActions({
  input,
  turnRunning,
  isReplaying,
  isSubmitting,
  replayText,
}: {
  input: string;
  turnRunning: boolean;
  isReplaying: boolean;
  isSubmitting: boolean;
  replayText: string | null | undefined;
}) {
  const inputEmpty = input.trim().length === 0;
  const busy = turnRunning || isReplaying;
  return {
    inputEmpty,
    canSubmit: !busy && (!inputEmpty || replayText === null),
    /** „Weiter“: a turn without input. */
    canContinue: inputEmpty && !busy && !isSubmitting && replayText === undefined,
  };
}
