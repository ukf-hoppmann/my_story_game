"""Rewind a single-member run to the state before one of its answered inputs."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TypeAlias

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_models import RewindPersistenceRequest
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import (
    GameStateOperationError,
    RunAccessDenied,
)
from story_game.application.player_input import NewPlayerInput, PlayerInputStatus
from story_game.application.ports import (
    GameRunReader,
    GameStateConflictError,
    GameStateNotFoundError,
    GameStateStoreError,
    GameStateTurnInProgressError,
    PlayerInputStore,
    RunRewinder,
)
from story_game.application.run_initiator import RunInitiator
from story_game.domain import DomainError, StableId


class RewindErrorKind(StrEnum):
    REWIND_MULTIPLAYER = "rewind_multiplayer"
    TURN_IN_PROGRESS = "turn_in_progress"
    INPUT_NOT_FOUND = "input_not_found"


@dataclass(frozen=True, slots=True)
class RewindError:
    """A rewind the rules do not allow."""

    kind: RewindErrorKind
    message: str

    def __post_init__(self) -> None:
        message = self.message.strip()
        if not message:
            raise ValueError("Eine Zurückspul-Ablehnung benötigt eine Meldung")
        object.__setattr__(self, "message", message)


RewindStoryError: TypeAlias = RewindError | GameStateOperationError


@dataclass(frozen=True, slots=True)
class RewindStoryToInputRequest:
    run_id: StableId
    initiator: RunInitiator
    input_id: StableId
    reopen_input: bool = False
    """Put the target input back to ``pending`` as part of the rewind."""
    replacement: NewPlayerInput | None = None
    """Store this input as ``pending`` in its place; the target stays ``archived``."""

    def __post_init__(self) -> None:
        if self.reopen_input and self.replacement is not None:
            raise ValueError("Eine Eingabe wird entweder wieder geöffnet oder ersetzt")


@dataclass(frozen=True, slots=True)
class RewoundStory:
    """``rewound`` is ``False`` for an input without a turn (a ``failed`` one):
    the run is already at the state before it, so nothing was written."""

    rewound: bool


class RewindStoryToInput:
    """Leaf: check the rules, then hand the rewind to the store in one call.

    The blocking rules live here (architecture rule 10): only a run with
    exactly one member, no ``pending`` input, and a target input of the run
    that is not archived. The store re-checks the ``pending`` rule under its
    lock, so a lost race is reported the same way.

    The request may also say what becomes of the input afterwards (reopen it or
    store a replacement). That wish goes into the same store call as the rewind
    (one transaction), so a crash never leaves a rewound run without an open
    input. A ``failed`` input has no turn: it is reopened or replaced by one
    transaction of the input store and nothing is rewound.
    """

    def __init__(
        self,
        run_reader: GameRunReader,
        inputs: PlayerInputStore,
        rewinder: RunRewinder,
    ) -> None:
        self._run_reader = run_reader
        self._inputs = inputs
        self._rewinder = rewinder

    def apply(
        self, request: RewindStoryToInputRequest
    ) -> OperationResult[RewoundStory, RewindStoryError]:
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
            if len(run.members) != 1:
                return Failure(
                    RewindError(
                        RewindErrorKind.REWIND_MULTIPLAYER,
                        "Zurückgespult wird nur in einem GameRun mit genau einem Mitglied.",
                    )
                )
            try:
                target = self._inputs.get(request.run_id, request.input_id)
            except GameStateNotFoundError:
                return Failure(_input_not_found())
            if target.status is PlayerInputStatus.ARCHIVED:
                return Failure(_input_not_found())
            open_input = self._inputs.open_input(request.run_id)
            if open_input is not None and open_input.status is PlayerInputStatus.PENDING:
                return Failure(_in_progress())
            if target.status is PlayerInputStatus.FAILED:
                try:
                    self._set_failed_input(request)
                except GameStateConflictError:
                    return Failure(_in_progress())
                except GameStateNotFoundError:
                    return Failure(_input_not_found())
                return Success(RewoundStory(rewound=False))
            try:
                self._rewinder.rewind(
                    RewindPersistenceRequest(
                        request.run_id,
                        run.current_revision,
                        request.input_id,
                        reopen_input=request.reopen_input,
                        replacement=request.replacement,
                    )
                )
            except GameStateTurnInProgressError:
                return Failure(_in_progress())
            except GameStateNotFoundError:
                return Failure(_input_not_found())
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
        return Success(RewoundStory(rewound=True))

    def _set_failed_input(self, request: RewindStoryToInputRequest) -> None:
        if request.reopen_input:
            self._inputs.reopen_failed(request.run_id, request.input_id)
        elif request.replacement is not None:
            self._inputs.replace_failed(
                request.run_id, request.input_id, request.replacement
            )


def _input_not_found() -> RewindError:
    return RewindError(
        RewindErrorKind.INPUT_NOT_FOUND,
        "Die Eingabe gehört nicht zu diesem GameRun oder ist archiviert.",
    )


def _in_progress() -> RewindError:
    return RewindError(
        RewindErrorKind.TURN_IN_PROGRESS,
        "In diesem GameRun läuft bereits ein Zug.",
    )
