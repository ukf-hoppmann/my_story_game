"""Set inputs that were still running when the backend stopped to ``failed``."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.player_input import PlayerInputFailure
from story_game.application.ports import GameStateStoreError, PlayerInputStore

INTERRUPTED = "interrupted"
INTERRUPTED_MESSAGE = "Durch Neustart des Backends abgebrochen"


@dataclass(frozen=True, slots=True)
class InterruptPendingTurnsRequest:
    pass


class InterruptPendingTurns:
    """Leaf: a half-finished turn is never resumed (persistence rule 2); its
    input becomes ``failed`` so the run is free again."""

    def __init__(self, inputs: PlayerInputStore) -> None:
        self._inputs = inputs

    def apply(
        self, request: InterruptPendingTurnsRequest
    ) -> OperationResult[int, GameStateOperationError]:
        del request
        try:
            count = self._inputs.fail_all_pending(
                PlayerInputFailure(INTERRUPTED, INTERRUPTED_MESSAGE)
            )
        except GameStateStoreError as error:
            return Failure(map_game_state_error(error))
        return Success(count)
