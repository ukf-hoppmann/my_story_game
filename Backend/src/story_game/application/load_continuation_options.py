"""Read a run's latest suggested next moves for a run member."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.game_state.membership import load_member_run
from story_game.application.ports import (
    ContinuationOptionsReader,
    GameRunReader,
    GameStateStoreError,
)
from story_game.domain import DomainError, StableId


@dataclass(frozen=True, slots=True)
class LoadContinuationOptionsRequest:
    run_id: StableId
    issuer: str
    subject: str


class LoadContinuationOptions:
    """Leaf: the suggested next moves stored with the run (empty when none).

    Not canonical: they are presentation data beside the game state.
    """

    def __init__(
        self, run_reader: GameRunReader, options: ContinuationOptionsReader
    ) -> None:
        self._run_reader = run_reader
        self._options = options

    def apply(
        self, request: LoadContinuationOptionsRequest
    ) -> OperationResult[tuple[str, ...], GameStateOperationError]:
        member = load_member_run(
            self._run_reader, request.run_id, request.issuer, request.subject
        )
        if isinstance(member, Failure):
            return member
        try:
            return Success(self._options.load_continuation_options(request.run_id))
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
