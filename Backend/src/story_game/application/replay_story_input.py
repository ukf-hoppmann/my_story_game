"""Re-narrate from a stored input ("Ab hier neu erzählen"): rewind, then set the input."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeAlias

from story_game.application.contracts import Failure, Operation, OperationResult, Success
from story_game.application.game_state.error_mapping import map_game_state_error
from story_game.application.game_state.errors import (
    GameStateOperationError,
    RunAccessDenied,
)
from story_game.application.player_input import NewPlayerInput, PlayerInput
from story_game.application.ports import (
    GameRunReader,
    GameStateNotFoundError,
    GameStateStoreError,
    PlayerInputStore,
)
from story_game.application.rewind_story_to_input import (
    RewindError,
    RewindErrorKind,
    RewindStoryError,
    RewindStoryToInputRequest,
    RewoundStory,
)
from story_game.application.run_initiator import RunInitiator
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.domain import DomainError, GameRunStatus, StableId

ReplayStoryInputError: TypeAlias = RewindStoryError | StoryTurnError


@dataclass(frozen=True, slots=True)
class ReplayStoryInputRequest:
    run_id: StableId
    initiator: RunInitiator
    input_id: StableId
    player_input: str | None = None
    """The edited text; ``None`` or a text equal to the stored one (after
    trimming) re-narrates the input unchanged."""


class ReplayStoryInput:
    """Composite Level 1: decide what becomes of the input, then rewind.

    Visible order: membership and ``active`` run → read the target input →
    policy (unchanged text reopens the same input, a changed text stores a new
    one in its place) → delegate to ``RewindStoryToInput``, which rewinds the
    run and sets the input in one store transaction → read the now ``pending``
    input. The background turn is started by the caller after this returns, so
    it never starts before the commit.
    """

    def __init__(
        self,
        run_reader: GameRunReader,
        inputs: PlayerInputStore,
        rewind: Operation[RewindStoryToInputRequest, RewoundStory, RewindStoryError],
        new_id: Callable[[], StableId] = StableId.new,
    ) -> None:
        self._run_reader = run_reader
        self._inputs = inputs
        self._rewind = rewind
        self._new_id = new_id

    def apply(
        self, request: ReplayStoryInputRequest
    ) -> OperationResult[PlayerInput, ReplayStoryInputError]:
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
                        "In diesem GameRun kann nicht neu erzählt werden, solange "
                        "er nicht aktiv ist.",
                    )
                )
            try:
                target = self._inputs.get(request.run_id, request.input_id)
            except GameStateNotFoundError:
                return Failure(
                    RewindError(
                        RewindErrorKind.INPUT_NOT_FOUND,
                        "Die Eingabe gehört nicht zu diesem GameRun.",
                    )
                )
            edited = (request.player_input or "").strip()
            if not edited or edited == target.text:
                rewind_request = RewindStoryToInputRequest(
                    request.run_id, initiator, request.input_id, reopen_input=True
                )
                replay_id = request.input_id
            else:
                replay_id = self._new_id()
                rewind_request = RewindStoryToInputRequest(
                    request.run_id,
                    initiator,
                    request.input_id,
                    replacement=NewPlayerInput(
                        replay_id,
                        request.run_id,
                        initiator.issuer,
                        initiator.subject,
                        edited,
                    ),
                )
            rewound = self._rewind.apply(rewind_request)
            if isinstance(rewound, Failure):
                return rewound
            return Success(self._inputs.get(request.run_id, replay_id))
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
