import { useEffect, useState } from "react";
import type { PlaySession } from "../ui/gamePage";
import { readDraft, writeDraft } from "../ui/drafts";

/** The unsent text of a game survives the app being ended. */
export function useStoredDraft(runId: string, session: PlaySession): void {
  const { input, setInput } = session.draft;
  const retelling = session.replay.target !== null;
  const [restored, setRestored] = useState(false);

  useEffect(() => {
    const stored = readDraft(runId);
    if (stored) setInput(stored);
    setRestored(true);
    // Once per game; `setInput` is a state setter.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runId]);

  useEffect(() => {
    // While retelling, the field holds the old turn's text, not a new one.
    if (restored && !retelling) writeDraft(runId, input);
  }, [restored, retelling, runId, input]);
}
