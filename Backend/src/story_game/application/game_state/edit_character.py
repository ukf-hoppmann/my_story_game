"""Persist the user's edit of one character as a revision without a turn."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.ports import GameStateStoreError, StateChangeWriter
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


@dataclass(frozen=True, slots=True)
class EditRunCharacterRequest:
    run_id: StableId
    base_revision: StateRevision
    edit: EditCharacter


class EditRunCharacter:
    """Leaf: the user decides, so the edit needs no approval step."""

    def __init__(
        self,
        writer: StateChangeWriter,
        new_id: Callable[[], StableId] = StableId.new,
    ) -> None:
        self.writer = writer
        self.new_id = new_id

    def apply(
        self, request: EditRunCharacterRequest
    ) -> OperationResult[GameState, GameStateOperationError]:
        changes = ApprovedChangeSet(self.new_id(), request.base_revision, (request.edit,))
        try:
            state = self.writer.commit_changes(
                StateChangePersistenceRequest(request.run_id, changes)
            )
        except (GameStateStoreError, DomainError) as error:
            return Failure(map_game_state_error(error))
        return Success(state)
