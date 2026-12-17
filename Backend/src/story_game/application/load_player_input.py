"""Read stored player inputs for a run member."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import (
    GameStateOperationError,
    RunAccessDenied,
)
from story_game.application.player_input import PlayerInput
from story_game.application.ports import (
    GameRunReader,
    GameStateStoreError,
    PlayerInputStore,
)
from story_game.domain import DomainError, GameRun, StableId


@dataclass(frozen=True, slots=True)
class LoadPlayerInputRequest:
    run_id: StableId
    issuer: str
    subject: str
    input_id: StableId


@dataclass(frozen=True, slots=True)
class LoadOpenPlayerInputRequest:
    run_id: StableId
    issuer: str
    subject: str


def _member_run(
    reader: GameRunReader, run_id: StableId, issuer: str, subject: str
) -> OperationResult[GameRun, GameStateOperationError]:
    try:
        run = reader.load_run(run_id)
    except (GameStateStoreError, DomainError) as error:
        return Failure(map_game_state_error(error))
    if not any(member.identity == (issuer, subject) for member in run.members):
        return Failure(
            RunAccessDenied("Die aufrufende Identität gehört nicht zu diesem GameRun.")
        )
    return Success(run)


class LoadPlayerInput:
    """Leaf: one input of a run by id."""

    def __init__(self, run_reader: GameRunReader, inputs: PlayerInputStore) -> None:
        self._run_reader = run_reader
        self._inputs = inputs

    def apply(
        self, request: LoadPlayerInputRequest
    ) -> OperationResult[PlayerInput, GameStateOperationError]:
        member = _member_run(
            self._run_reader, request.run_id, request.issuer, request.subject
        )
        if isinstance(member, Failure):
            return member
        try:
            return Success(self._inputs.get(request.run_id, request.input_id))
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))


class LoadOpenPlayerInput:
    """Leaf: the run's latest ``pending`` or ``failed`` input, or ``None``."""

    def __init__(self, run_reader: GameRunReader, inputs: PlayerInputStore) -> None:
        self._run_reader = run_reader
        self._inputs = inputs

    def apply(
        self, request: LoadOpenPlayerInputRequest
    ) -> OperationResult[PlayerInput | None, GameStateOperationError]:
        member = _member_run(
            self._run_reader, request.run_id, request.issuer, request.subject
        )
        if isinstance(member, Failure):
            return member
        try:
            return Success(self._inputs.open_input(request.run_id))
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
