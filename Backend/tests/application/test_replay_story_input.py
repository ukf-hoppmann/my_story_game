from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.game_state import RunAccessDenied, RunNotFound
from story_game.application.player_input import (
    NewPlayerInput,
    PlayerInputFailure,
    PlayerInputStatus,
)
from story_game.application.replay_story_input import (
    ReplayStoryInput,
    ReplayStoryInputRequest,
)
from story_game.application.rewind_story_to_input import (
    RewindErrorKind,
    RewindStoryToInput,
)
from story_game.application.story_turn_errors import StoryTurnError, StoryTurnErrorKind
from story_game.domain import GameRole, GameRunMember, GameRunStatus
from tests.application.player_input_double import InMemoryPlayerInputStore
from tests.application.test_rewind_story_to_input import RecordingRewinder, answered
from tests.application.test_submit_story_turn import INITIATOR, RUN_ID, RunReader, run
from tests.ids import sid


def operation(game_run=None, inputs=None, rewinder=None):
    inputs = inputs or InMemoryPlayerInputStore()
    rewinder = rewinder or RecordingRewinder()
    reader = RunReader(game_run or run())
    ids = iter(sid(f"new-{number}") for number in range(1, 10))
    replay = ReplayStoryInput(
        reader,
        inputs,
        RewindStoryToInput(reader, inputs, rewinder),
        new_id=lambda: next(ids),
    )
    return replay, inputs, rewinder


def request(player_input=None, input_id=sid("a"), initiator=INITIATOR):
    return ReplayStoryInputRequest(RUN_ID, initiator, input_id, player_input)


class ApplyingRewinder(RecordingRewinder):
    """Does what the store does inside its rewind transaction for the inputs."""

    def __init__(self, inputs: InMemoryPlayerInputStore) -> None:
        super().__init__()
        self.inputs = inputs

    def rewind(self, rewind_request):
        result = super().rewind(rewind_request)
        target = self.inputs.inputs[rewind_request.input_id]
        archived = replace(
            target, status=PlayerInputStatus.ARCHIVED, archived_at=datetime.now(UTC)
        )
        self.inputs.inputs[target.input_id] = archived
        if rewind_request.reopen_input:
            self.inputs.inputs[target.input_id] = replace(
                archived, status=PlayerInputStatus.PENDING, turn_id=None, archived_at=None
            )
        elif rewind_request.replacement is not None:
            self.inputs.create_pending(rewind_request.replacement)
        return result


def applying(game_run=None):
    inputs = InMemoryPlayerInputStore()
    return operation(game_run, inputs, ApplyingRewinder(inputs))


@pytest.mark.parametrize("text", [None, "", "   ", "Ich gehe.", "  Ich gehe.  "])
def test_a_missing_or_unchanged_text_reopens_the_same_input(text) -> None:
    replay, inputs, rewinder = applying()
    answered(inputs)

    result = replay.apply(request(text))

    assert isinstance(result, Success), result
    assert result.data.input_id == sid("a")
    assert result.data.status is PlayerInputStatus.PENDING
    assert len(inputs.inputs) == 1
    [sent] = rewinder.requests
    assert sent.reopen_input is True and sent.replacement is None


def test_a_changed_text_archives_the_old_input_and_stores_a_new_pending_one() -> None:
    replay, inputs, rewinder = applying()
    answered(inputs)

    result = replay.apply(request("  Ich bleibe.  "))

    assert isinstance(result, Success), result
    assert result.data.input_id == sid("new-1")
    assert result.data.status is PlayerInputStatus.PENDING
    assert result.data.text == "Ich bleibe."
    assert (result.data.issuer, result.data.subject) == (INITIATOR.issuer, INITIATOR.subject)
    assert inputs.inputs[sid("a")].status is PlayerInputStatus.ARCHIVED
    [sent] = rewinder.requests
    assert sent.reopen_input is False and sent.replacement.input_id == sid("new-1")


def test_the_rewind_and_the_input_go_to_the_store_in_one_call() -> None:
    replay, inputs, rewinder = operation()
    answered(inputs)

    replay.apply(request("Anders"))

    assert len(rewinder.requests) == 1
    assert rewinder.requests[0].replacement.text == "Anders"


def _failed(inputs):
    created = inputs.create_pending(
        NewPlayerInput(sid("f"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Ich falle.")
    )
    inputs.mark_failed(RUN_ID, created.input_id, PlayerInputFailure("model_timeout", "x", 5.0))


def test_a_failed_input_is_reopened_or_replaced_without_a_rewind() -> None:
    replay, inputs, rewinder = operation()
    _failed(inputs)

    reopened = replay.apply(request(None, sid("f")))

    assert reopened.data.input_id == sid("f")
    assert reopened.data.status is PlayerInputStatus.PENDING and reopened.data.failure is None

    inputs.mark_failed(RUN_ID, sid("f"), PlayerInputFailure("model_timeout", "x", 5.0))
    replaced = replay.apply(request("Neu", sid("f")))

    assert replaced.data.input_id == sid("new-1")
    assert inputs.inputs[sid("f")].status is PlayerInputStatus.ARCHIVED
    assert rewinder.requests == []


def test_an_inactive_run_cannot_be_replayed() -> None:
    replay, inputs, rewinder = operation(run(GameRunStatus.DRAFT))
    answered(inputs)

    result = replay.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.RUN_NOT_ACTIVE
    assert isinstance(result.error, StoryTurnError)
    assert rewinder.requests == []


def test_rewind_rules_are_reported_unchanged() -> None:
    multi = run()
    multi = replace(
        multi, members=(*multi.members, GameRunMember("https://x", "friend", GameRole.PLAYER, ()))
    )
    cases = []
    replay, inputs, _ = operation(multi)
    answered(inputs)
    cases.append((replay.apply(request()), RewindErrorKind.REWIND_MULTIPLAYER))

    replay, inputs, _ = operation()
    answered(inputs)
    inputs.create_pending(
        NewPlayerInput(sid("p"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Läuft")
    )
    cases.append((replay.apply(request()), RewindErrorKind.TURN_IN_PROGRESS))

    replay, _, _ = operation()
    cases.append((replay.apply(request(input_id=sid("missing"))), RewindErrorKind.INPUT_NOT_FOUND))

    for result, kind in cases:
        assert isinstance(result, Failure)
        assert result.error.kind is kind


def test_an_archived_input_is_not_found() -> None:
    replay, inputs, rewinder = operation()
    done = answered(inputs)
    inputs.inputs[done.input_id] = replace(done, status=PlayerInputStatus.ARCHIVED)

    result = replay.apply(request())

    assert result.error.kind is RewindErrorKind.INPUT_NOT_FOUND
    assert rewinder.requests == []


def test_a_non_member_and_an_unknown_run_are_reported_as_such() -> None:
    inputs = InMemoryPlayerInputStore()
    answered(inputs)
    stranger = replace(INITIATOR, subject="stranger")

    denied = operation(inputs=inputs)[0].apply(request(initiator=stranger))
    reader = RunReader(None)
    missing = ReplayStoryInput(
        reader, inputs, RewindStoryToInput(reader, inputs, RecordingRewinder())
    ).apply(request())

    assert isinstance(denied.error, RunAccessDenied)
    assert isinstance(missing.error, RunNotFound)
