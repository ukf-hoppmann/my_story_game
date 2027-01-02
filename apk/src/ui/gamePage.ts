// The fixed interface between the frame of a game (app/GameFrame) and its pages.
import type { usePlaySession } from "@web/features/play/usePlaySession";
import type { GameDocument } from "@web/api/types";

/** One playing session of the open game, held by the frame across its pages. */
export type PlaySession = ReturnType<typeof usePlaySession>;

export interface GamePageProps {
  runId: string;
  /** The loaded run; the frame shows a page only once it is there. */
  doc: GameDocument;
  session: PlaySession;
}
