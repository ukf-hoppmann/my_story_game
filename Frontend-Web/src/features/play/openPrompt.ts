import type { PlayerInputError, PlayerInputStatus } from "../../api/types";

/** An input of the player whose turn is not in the story yet: it is being
 *  narrated (`pending`) or it failed. */
export interface OpenPrompt {
  /** `null` when the story continues without an input: no player line then. */
  text: string | null;
  status: Extract<PlayerInputStatus, "pending" | "failed">;
  error: PlayerInputError | null;
}
