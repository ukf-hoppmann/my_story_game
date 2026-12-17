from __future__ import annotations

from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.game_state import RunAccessDenied, RunNotFound
from story_game.application.player_input import PlayerInputFailure, PlayerInputStatus
from story_game.application.ports import GameStateNotFoundError
from story_game.application.run_initiator import RunInitiator
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.application.submit_story_turn import (
    SubmitStoryTurn,
    SubmitStoryTurnRequest,
)
from story_game.domain import (
    GameRole,
    GameRun,
    GameRunMember,
    GameRunStatus,
    StateRevision,
)
from tests.application.player_input_double import InMemoryPlayerInputStore
from tests.ids import sid

RUN_ID = sid("run")
INITIATOR = RunInitiator("https://identity.example/realms/story", "user-1")


def run(status: GameRunStatus = GameRunStatus.ACTIVE) -> GameRun:
    timestamp = datetime(2026, 8, 17, tzinfo=UTC)
    return GameRun(
        RUN_ID,
        "Marens Reise",
        status,
        StateRevision(1),
        (GameRunMember(INITIATOR.issuer, INITIATOR.subject, GameRole.OWNER, ()),),
        timestamp,
        timestamp,
    )


class RunReader:
    def __init__(self, loaded: GameRun | None) -> None:
        self.loaded = loaded

    def load_run(self, run_id):
        if self.loaded is None:
            raise GameStateNotFoundError("kein Run")
        return self.loaded


def operation(game_run: GameRun | None = None, inputs=None):
    inputs = inputs or InMemoryPlayerInputStore()
    ids = iter(sid(f"input-{number}") for number in range(1, 20))
    return (
        SubmitStoryTurn(RunReader(game_run or run()), inputs, new_id=lambda: next(ids)),
        inputs,
    )


def request(text: str = "  Ich gehe hinaus.  ", initiator=INITIATOR):
    return SubmitStoryTurnRequest(RUN_ID, initiator, text)


def test_a_submission_stores_the_trimmed_input_as_pending() -> None:
    submit, inputs = operation()

    result = submit.apply(request())

    assert isinstance(result, Success), result
    assert result.data.input_id == sid("input-1")
    assert result.data.status is PlayerInputStatus.PENDING
    stored = inputs.get(RUN_ID, sid("input-1"))
    assert stored.text == "Ich gehe hinaus."
    assert (stored.issuer, stored.subject) == (INITIATOR.issuer, INITIATOR.subject)


def test_an_empty_submission_cannot_be_built() -> None:
    with pytest.raises(ValueError):
        request("   ")


def test_a_second_submission_while_one_is_pending_is_rejected_and_stores_nothing() -> None:
    submit, inputs = operation()
    submit.apply(request())

    result = submit.apply(request("Noch etwas."))

    assert isinstance(result, Failure)
    assert isinstance(result.error, StoryTurnError)
    assert result.error.kind is StoryTurnErrorKind.TURN_IN_PROGRESS
    assert len(inputs.inputs) == 1


def test_a_failed_input_is_archived_and_replaced_by_the_new_one() -> None:
    submit, inputs = operation()
    first = submit.apply(request("Erste."))
    inputs.mark_failed(RUN_ID, first.data.input_id, PlayerInputFailure("model_failure", "x"))

    result = submit.apply(request("Zweite."))

    assert isinstance(result, Success), result
    assert inputs.get(RUN_ID, first.data.input_id).status is PlayerInputStatus.ARCHIVED
    assert inputs.open_input(RUN_ID).input_id == result.data.input_id


def test_a_draft_run_does_not_accept_a_turn() -> None:
    submit, inputs = operation(run(GameRunStatus.DRAFT))

    result = submit.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.RUN_NOT_ACTIVE
    assert inputs.inputs == {}


def test_a_non_member_is_denied_and_nothing_is_stored() -> None:
    submit, inputs = operation()

    result = submit.apply(request(initiator=RunInitiator("https://x", "stranger")))

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunAccessDenied)
    assert inputs.inputs == {}


def test_an_unknown_run_is_not_found() -> None:
    submit = SubmitStoryTurn(RunReader(None), InMemoryPlayerInputStore())

    result = submit.apply(request())

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunNotFound)


def test_losing_the_race_for_the_pending_slot_is_reported_as_in_progress() -> None:
    class RacyStore(InMemoryPlayerInputStore):
        def open_input(self, run_id):
            return None  # the competing input appears after this check

    inputs = RacyStore()
    submit, _ = operation(inputs=inputs)
    submit.apply(request())

    result = submit.apply(request("Gleichzeitig."))

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.TURN_IN_PROGRESS
