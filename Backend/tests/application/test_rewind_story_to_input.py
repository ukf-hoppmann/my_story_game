from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.game_state import (
    RunAccessDenied,
    RunConflict,
    RunNotFound,
    StateStoreUnavailable,
)
from story_game.application.player_input import (
    NewPlayerInput,
    PlayerInputFailure,
    PlayerInputStatus,
)
from story_game.application.ports import (
    GameStateConflictError,
    GameStateNotFoundError,
    GameStateStoreError,
    GameStateTurnInProgressError,
)
from story_game.application.rewind_story_to_input import (
    RewindError,
    RewindErrorKind,
    RewindStoryToInput,
    RewindStoryToInputRequest,
    RewoundStory,
)
from story_game.domain import GameRole, GameRunMember, StateRevision
from tests.application.player_input_double import InMemoryPlayerInputStore
from tests.application.test_submit_story_turn import INITIATOR, RUN_ID, RunReader, run
from tests.ids import sid

TURN_ID = sid("turn-1")


class RecordingRewinder:
    """Stands in for the store: remembers the request or raises what it is told to."""

    def __init__(self, raises: Exception | None = None) -> None:
        self.requests: list = []
        self.raises = raises

    def rewind(self, request):
        self.requests.append(request)
        if self.raises is not None:
            raise self.raises
        return object()


def answered(inputs: InMemoryPlayerInputStore, name: str = "a"):
    """A ``done`` input with a turn, as the commit leaves it."""
    created = inputs.create_pending(
        NewPlayerInput(sid(name), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Ich gehe.")
    )
    inputs.inputs[created.input_id] = replace(
        created, status=PlayerInputStatus.DONE, turn_id=TURN_ID
    )
    return inputs.inputs[created.input_id]


def operation(game_run=None, inputs=None, rewinder=None):
    inputs = inputs or InMemoryPlayerInputStore()
    rewinder = rewinder or RecordingRewinder()
    return RewindStoryToInput(RunReader(game_run or run()), inputs, rewinder), inputs, rewinder


def request(input_id=sid("a"), initiator=INITIATOR):
    return RewindStoryToInputRequest(RUN_ID, initiator, input_id)


def test_an_answered_input_is_rewound_on_the_current_revision() -> None:
    rewind, inputs, rewinder = operation()
    answered(inputs)

    result = rewind.apply(request())

    assert isinstance(result, Success), result
    assert [(r.run_id, r.base_revision, r.input_id) for r in rewinder.requests] == [
        (RUN_ID, StateRevision(1), sid("a"))
    ]
    assert result.data == RewoundStory(rewound=True)


def test_a_failed_input_has_no_turn_so_nothing_is_rewound() -> None:
    rewind, inputs, rewinder = operation()
    created = inputs.create_pending(
        NewPlayerInput(sid("f"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Ich falle.")
    )
    inputs.mark_failed(RUN_ID, created.input_id, PlayerInputFailure("model_failure", "x"))

    result = rewind.apply(request(sid("f")))

    assert result == Success(RewoundStory(rewound=False))
    assert rewinder.requests == []


def test_a_run_with_several_members_is_rejected_before_anything_is_touched() -> None:
    multi = run()
    multi = replace(
        multi,
        members=(*multi.members, GameRunMember("https://x", "friend", GameRole.PLAYER, ())),
    )
    rewind, inputs, rewinder = operation(multi)
    answered(inputs)

    result = rewind.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is RewindErrorKind.REWIND_MULTIPLAYER
    assert rewinder.requests == []


def test_a_pending_input_of_the_run_blocks_the_rewind() -> None:
    rewind, inputs, rewinder = operation()
    answered(inputs)
    inputs.create_pending(
        NewPlayerInput(sid("p"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Läuft")
    )

    result = rewind.apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is RewindErrorKind.TURN_IN_PROGRESS
    assert rewinder.requests == []


def test_the_pending_input_itself_cannot_be_the_target() -> None:
    rewind, inputs, rewinder = operation()
    inputs.create_pending(
        NewPlayerInput(sid("p"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Läuft")
    )

    result = rewind.apply(request(sid("p")))

    assert result.error.kind is RewindErrorKind.TURN_IN_PROGRESS
    assert rewinder.requests == []


def test_an_unknown_or_archived_input_is_not_found() -> None:
    rewind, inputs, rewinder = operation()
    done = answered(inputs)
    inputs.inputs[done.input_id] = replace(
        done, status=PlayerInputStatus.ARCHIVED, archived_at=datetime.now(UTC)
    )

    for input_id in (sid("missing"), done.input_id):
        result = rewind.apply(request(input_id))
        assert isinstance(result, Failure)
        assert result.error.kind is RewindErrorKind.INPUT_NOT_FOUND
    assert rewinder.requests == []


def test_a_non_member_and_an_unknown_run_are_reported_as_such() -> None:
    inputs = InMemoryPlayerInputStore()
    answered(inputs)
    stranger = replace(INITIATOR, subject="stranger")

    denied = operation(inputs=inputs)[0].apply(request(initiator=stranger))
    missing = RewindStoryToInput(RunReader(None), inputs, RecordingRewinder()).apply(request())

    assert isinstance(denied.error, RunAccessDenied)
    assert isinstance(missing.error, RunNotFound)


@pytest.mark.parametrize(
    ("raised", "check"),
    [
        (GameStateTurnInProgressError("läuft"), lambda e: e.kind is RewindErrorKind.TURN_IN_PROGRESS),
        (GameStateNotFoundError("weg"), lambda e: e.kind is RewindErrorKind.INPUT_NOT_FOUND),
        (GameStateConflictError("Revision"), lambda e: isinstance(e, RunConflict)),
        (GameStateStoreError("db"), lambda e: isinstance(e, StateStoreUnavailable)),
    ],
)
def test_store_failures_become_typed_failures(raised, check) -> None:
    rewind, inputs, _ = operation(rewinder=RecordingRewinder(raised))
    answered(inputs)

    result = rewind.apply(request())

    assert isinstance(result, Failure)
    assert check(result.error)


def test_a_rewind_error_needs_a_message() -> None:
    with pytest.raises(ValueError):
        RewindError(RewindErrorKind.INPUT_NOT_FOUND, "  ")


def test_the_input_wish_travels_in_the_same_store_call_as_the_rewind() -> None:
    rewind, inputs, rewinder = operation()
    answered(inputs)
    replacement = NewPlayerInput(sid("n"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Anders")

    reopened = rewind.apply(replace(request(), reopen_input=True))
    replaced = rewind.apply(replace(request(), replacement=replacement))

    assert isinstance(reopened, Success) and isinstance(replaced, Success)
    assert [(r.reopen_input, r.replacement) for r in rewinder.requests] == [
        (True, None),
        (False, replacement),
    ]
    # The leaf itself writes no input: the store does, inside the rewind.
    assert inputs.inputs[sid("a")].status is PlayerInputStatus.DONE


def _failed_input(inputs):
    created = inputs.create_pending(
        NewPlayerInput(sid("f"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Ich falle.")
    )
    inputs.mark_failed(RUN_ID, created.input_id, PlayerInputFailure("model_failure", "x"))


def test_a_failed_input_is_reopened_without_a_rewind() -> None:
    rewind, inputs, rewinder = operation()
    _failed_input(inputs)

    result = rewind.apply(replace(request(sid("f")), reopen_input=True))

    assert result == Success(RewoundStory(rewound=False))
    assert inputs.inputs[sid("f")].status is PlayerInputStatus.PENDING
    assert rewinder.requests == []


def test_a_failed_input_is_replaced_without_a_rewind() -> None:
    rewind, inputs, rewinder = operation()
    _failed_input(inputs)
    replacement = NewPlayerInput(sid("n"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Anders")

    result = rewind.apply(replace(request(sid("f")), replacement=replacement))

    assert result == Success(RewoundStory(rewound=False))
    assert inputs.inputs[sid("f")].status is PlayerInputStatus.ARCHIVED
    assert inputs.inputs[sid("n")].status is PlayerInputStatus.PENDING
    assert rewinder.requests == []


def test_a_lost_race_for_a_failed_input_is_reported_as_a_turn_in_progress() -> None:
    class Racing(InMemoryPlayerInputStore):
        def reopen_failed(self, run_id, input_id):
            raise GameStateConflictError("anderer Zug läuft")

    rewind, inputs, _ = operation(inputs=Racing())
    _failed_input(inputs)

    result = rewind.apply(replace(request(sid("f")), reopen_input=True))

    assert isinstance(result, Failure)
    assert result.error.kind is RewindErrorKind.TURN_IN_PROGRESS


def test_a_request_cannot_both_reopen_and_replace() -> None:
    replacement = NewPlayerInput(sid("n"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Anders")
    with pytest.raises(ValueError):
        replace(request(), reopen_input=True, replacement=replacement)
