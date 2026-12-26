/** What the prompt field currently allows. `replayText` is the stored text of
 *  the input being retold: `undefined` without one, `null` for a turn without
 *  input, which may be sent again with an empty field. */
export function allowedActions({
  input,
  turnRunning,
  isReplaying,
  replayText,
}: {
  input: string;
  turnRunning: boolean;
  isReplaying: boolean;
  replayText: string | null | undefined;
}) {
  const inputEmpty = input.trim().length === 0;
  // Without an own text the button beside the field lets the story continue.
  const offersContinue = inputEmpty && replayText === undefined;
  return {
    inputEmpty,
    offersContinue,
    // Only the retelling of a turn that had an input needs a text.
    canSubmit: !turnRunning && !isReplaying && (offersContinue || !inputEmpty || replayText === null),
  };
}
