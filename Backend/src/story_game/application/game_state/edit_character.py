"""Persist the user's edit of one character as a revision without a turn."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.ports import (
    GameRunReader,
    GameStateStoreError,
    StateChangeWriter,
)
from story_game.application.run_initiator import RunInitiator
from story_game.domain import (
    ApprovedChangeSet,
    DomainError,
    EditCharacter,
    GameState,
    StableId,
    StateRevision,
)

from .error_mapping import map_game_state_error
from .errors import GameStateOperationError
from .membership import load_member_run


@dataclass(frozen=True, slots=True)
class EditRunCharacterRequest:
    run_id: StableId
    initiator: RunInitiator
    base_revision: StateRevision
    edit: EditCharacter


class EditRunCharacter:
    """Leaf: the user decides, so the edit needs no approval step."""

    def __init__(
        self,
        run_reader: GameRunReader,
        writer: StateChangeWriter,
        new_id: Callable[[], StableId] = StableId.new,
    ) -> None:
        self.run_reader = run_reader
        self.writer = writer
        self.new_id = new_id

    def apply(
        self, request: EditRunCharacterRequest
    ) -> OperationResult[GameState, GameStateOperationError]:
        member = load_member_run(
            self.run_reader,
            request.run_id,
            request.initiator.issuer,
            request.initiator.subject,
        )
        if isinstance(member, Failure):
            return member
        changes = ApprovedChangeSet(self.new_id(), request.base_revision, (request.edit,))
        try:
            state = self.writer.commit_changes(
                StateChangePersistenceRequest(request.run_id, changes)
            )
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
        return Success(state)
