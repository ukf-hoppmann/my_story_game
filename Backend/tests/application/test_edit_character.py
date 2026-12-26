"""The user edits a character outside a turn: one new revision, nothing else."""

from __future__ import annotations

import pytest

from story_game.application import Failure, Success
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.game_state import (
    EditRunCharacter,
    EditRunCharacterRequest,
    RunConflict,
    RunNotFound,
    RunTurnInProgress,
    StateRejected,
)
from story_game.application.ports import (
    GameStateConflictError,
    GameStateNotFoundError,
    GameStateTurnInProgressError,
)
from story_game.domain import (
    CharacterProfile,
    EditCharacter,
    InvariantCode,
    StateRevision,
    ValidationError,
)
from tests.ids import sid

REQUEST = EditRunCharacterRequest(
    sid("run"),
    StateRevision(3),
    EditCharacter(sid("brina"), "Führt die Bibliothek.", CharacterProfile(age="40")),
)


class Writer:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.request: StateChangePersistenceRequest | None = None

    def commit_changes(self, request: StateChangePersistenceRequest) -> str:
        self.request = request
        if self.error is not None:
            raise self.error
        return "state"


def test_the_edit_is_the_only_change_of_a_revision_without_a_turn() -> None:
    writer = Writer()

    result = EditRunCharacter(writer, lambda: sid("change")).apply(REQUEST)

    assert result == Success("state")
    assert writer.request is not None
    assert writer.request.run_id == REQUEST.run_id
    assert writer.request.changes.base_revision == StateRevision(3)
    assert writer.request.changes.changes == (REQUEST.edit,)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (GameStateConflictError("alt"), RunConflict("alt")),
        (GameStateTurnInProgressError("läuft"), RunTurnInProgress("läuft")),
        (GameStateNotFoundError("weg"), RunNotFound("weg")),
        (
            ValidationError("nein", code=InvariantCode.ENTITY_PROFILE_KIND),
            StateRejected("nein"),
        ),
    ],
)
def test_expected_failures_are_values(error: Exception, expected: object) -> None:
    result = EditRunCharacter(Writer(error), lambda: sid("change")).apply(REQUEST)

    assert result == Failure(expected)
