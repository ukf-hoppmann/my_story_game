"""The user edits a character outside a turn: one new revision, nothing else."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from story_game.application import Failure, RunInitiator, Success
from story_game.application.game_models import StateChangePersistenceRequest
from story_game.application.game_state import (
    EditRunCharacter,
    EditRunCharacterRequest,
    RunAccessDenied,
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
    GameRole,
    GameRun,
    GameRunMember,
    GameRunStatus,
    InvariantCode,
    StateRevision,
    ValidationError,
)
from tests.ids import sid

CALLER = RunInitiator("issuer", "subject")

REQUEST = EditRunCharacterRequest(
    sid("run"),
    CALLER,
    StateRevision(3),
    EditCharacter(sid("brina"), "Führt die Bibliothek.", CharacterProfile(age="40")),
)


class Runs:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    def load_run(self, run_id: object) -> GameRun:
        if self.error is not None:
            raise self.error
        now = datetime(2026, 8, 6, tzinfo=UTC)
        return GameRun(
            REQUEST.run_id,
            "Lauf",
            GameRunStatus.ACTIVE,
            StateRevision(3),
            (GameRunMember(CALLER.issuer, CALLER.subject, GameRole.OWNER),),
            now,
            now,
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

    result = EditRunCharacter(Runs(), writer, lambda: sid("change")).apply(REQUEST)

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
    result = EditRunCharacter(Runs(), Writer(error), lambda: sid("change")).apply(REQUEST)

    assert result == Failure(expected)


def test_a_non_member_is_denied_and_nothing_is_written() -> None:
    writer = Writer()
    request = replace(REQUEST, initiator=RunInitiator("issuer", "stranger"))

    result = EditRunCharacter(Runs(), writer, lambda: sid("change")).apply(request)

    assert result == Failure(
        RunAccessDenied("Die aufrufende Identität gehört nicht zu diesem GameRun.")
    )
    assert writer.request is None


def test_an_unknown_run_is_reported_before_anything_is_written() -> None:
    writer = Writer()
    runs = Runs(GameStateNotFoundError("weg"))

    result = EditRunCharacter(runs, writer, lambda: sid("change")).apply(REQUEST)

    assert result == Failure(RunNotFound("weg"))
    assert writer.request is None
