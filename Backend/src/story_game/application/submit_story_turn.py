"""Accept a player input: store it as ``pending`` before any model runs."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeAlias

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import (
    GameStateOperationError,
    RunAccessDenied,
)
from story_game.application.player_input import (
    NewPlayerInput,
    PlayerInput,
    PlayerInputStatus,
)
from story_game.application.ports import (
    GameRunReader,
    GameStateConflictError,
    GameStateStoreError,
    PlayerInputStore,
)
from story_game.application.run_initiator import RunInitiator
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.domain import DomainError, GameRunStatus, StableId

SubmitStoryTurnError: TypeAlias = StoryTurnError | GameStateOperationError


@dataclass(frozen=True, slots=True)
class SubmitStoryTurnRequest:
    run_id: StableId
    initiator: RunInitiator
    player_input: str | None
    """``None`` lets the story continue; an empty text is invalid."""

    def __post_init__(self) -> None:
        if self.player_input is None:
            return
        player_input = self.player_input.strip()
        if not player_input:
            raise ValueError("Die Spielereingabe darf nicht leer sein")
        object.__setattr__(self, "player_input", player_input)


class SubmitStoryTurn:
    """Leaf: check the caller and the run, then store the input as ``pending``.

    A ``failed`` input of the run is archived first, so the new input replaces
    it. Archiving and creating are two store calls, not one transaction
    (root rule 5); a lost race for the single ``pending`` slot is reported as
    ``turn_in_progress``.
    """

    def __init__(
        self,
        run_reader: GameRunReader,
        inputs: PlayerInputStore,
        new_id: Callable[[], StableId] = StableId.new,
    ) -> None:
        self._run_reader = run_reader
        self._inputs = inputs
        self._new_id = new_id

    def apply(
        self, request: SubmitStoryTurnRequest
    ) -> OperationResult[PlayerInput, SubmitStoryTurnError]:
        initiator = request.initiator
        try:
            run = self._run_reader.load_run(request.run_id)
            if not any(
                member.identity == (initiator.issuer, initiator.subject)
                for member in run.members
            ):
                return Failure(
                    RunAccessDenied(
                        "Die aufrufende Identität gehört nicht zu diesem GameRun."
                    )
                )
            if run.status is not GameRunStatus.ACTIVE:
                return Failure(
                    StoryTurnError(
                        StoryTurnErrorKind.RUN_NOT_ACTIVE,
                        "In diesem GameRun kann kein Zug gespielt werden, solange "
                        "er nicht aktiv ist.",
                    )
                )
            open_input = self._inputs.open_input(request.run_id)
            if open_input is not None and open_input.status is PlayerInputStatus.PENDING:
                return Failure(_in_progress())
            self._inputs.archive_failed(request.run_id)
            created = self._inputs.create_pending(
                NewPlayerInput(
                    self._new_id(),
                    request.run_id,
                    initiator.issuer,
                    initiator.subject,
                    request.player_input,
                )
            )
        except GameStateConflictError:
            return Failure(_in_progress())
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
        return Success(created)


def _in_progress() -> StoryTurnError:
    return StoryTurnError(
        StoryTurnErrorKind.TURN_IN_PROGRESS,
        "In diesem GameRun läuft bereits ein Zug.",
    )
