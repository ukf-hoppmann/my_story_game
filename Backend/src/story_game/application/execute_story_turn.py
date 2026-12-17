"""Run a stored input's turn and record how it ended on the input."""

from __future__ import annotations

from story_game.application.contracts import Failure, OperationResult
from story_game.application.diagnostics import DiagnosticsLog, NullDiagnosticsLog
from story_game.application.game_state.errors import GameStateOperationError
from story_game.application.play_story_turn import (
    PlayedStoryTurn,
    PlayStoryTurn,
    PlayStoryTurnRequest,
    StoryTurnWorkflowError,
)
from story_game.application.player_input import PlayerInputFailure
from story_game.application.ports import GameStateStoreError, PlayerInputStore
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind

INTERNAL_ERROR = "internal_error"
_INTERNAL_MESSAGE = "Beim Erzählen ist ein interner Fehler aufgetreten."


class ExecuteStoryTurn:
    """Run ``PlayStoryTurn`` and set the input ``failed`` when the turn does not
    complete, so the run's single pending slot never stays blocked.

    ``done`` is set by the commit itself. An unexpected exception marks the
    input ``internal_error`` and is re-raised (root rule 2): the caller owns
    logging it.
    """

    def __init__(
        self,
        play: PlayStoryTurn,
        inputs: PlayerInputStore,
        diagnostics: DiagnosticsLog = NullDiagnosticsLog(),
    ) -> None:
        self._play = play
        self._inputs = inputs
        self._diagnostics = diagnostics

    def apply(
        self, request: PlayStoryTurnRequest
    ) -> OperationResult[PlayedStoryTurn, StoryTurnWorkflowError]:
        try:
            result = self._play.apply(request)
        except Exception:
            self._mark_failed(request, PlayerInputFailure(INTERNAL_ERROR, _INTERNAL_MESSAGE))
            raise
        if isinstance(result, Failure):
            self._mark_failed(request, _failure_of(result.error))
        return result

    def _mark_failed(
        self, request: PlayStoryTurnRequest, failure: PlayerInputFailure
    ) -> None:
        """A store failure here must not mask the cause of the turn's failure."""
        try:
            self._inputs.mark_failed(request.run_id, request.input_id, failure)
        except GameStateStoreError:
            self._diagnostics.trace(
                "execute_story_turn.input_not_marked_failed",
                run_id=str(request.run_id),
                input_id=str(request.input_id),
            )


def _failure_of(error: StoryTurnWorkflowError) -> PlayerInputFailure:
    if isinstance(error, (StoryTurnError, ContextSelectionError)):
        timeout = None
        if (
            isinstance(error, StoryTurnError)
            and error.kind is StoryTurnErrorKind.MODEL_TIMEOUT
            and error.cause is not None
        ):
            timeout = error.cause.timeout_seconds
        return PlayerInputFailure(error.kind.value, error.message, timeout)
    assert isinstance(error, GameStateOperationError)
    return PlayerInputFailure(INTERNAL_ERROR, error.detail)
