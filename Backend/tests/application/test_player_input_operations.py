from __future__ import annotations

from story_game.application import Failure, Success
from story_game.application.game_state import RunAccessDenied, RunNotFound
from story_game.application.interrupt_pending_turns import (
    INTERRUPTED,
    InterruptPendingTurns,
    InterruptPendingTurnsRequest,
)
from story_game.application.load_player_input import (
    LoadOpenPlayerInput,
    LoadOpenPlayerInputRequest,
    LoadPlayerInput,
    LoadPlayerInputRequest,
)
from story_game.application.player_input import (
    NewPlayerInput,
    PlayerInputFailure,
    PlayerInputStatus,
)
from tests.application.player_input_double import InMemoryPlayerInputStore
from tests.application.test_submit_story_turn import INITIATOR, RUN_ID, RunReader, run
from tests.ids import sid

STRANGER = ("https://x", "stranger")


def stored(inputs: InMemoryPlayerInputStore, name: str = "a", text: str = "Ich gehe."):
    new = NewPlayerInput(sid(name), RUN_ID, INITIATOR.issuer, INITIATOR.subject, text)
    return inputs.create_pending(new)


def test_a_member_loads_an_input_of_the_run() -> None:
    inputs = InMemoryPlayerInputStore()
    created = stored(inputs)

    result = LoadPlayerInput(RunReader(run()), inputs).apply(
        LoadPlayerInputRequest(RUN_ID, INITIATOR.issuer, INITIATOR.subject, created.input_id)
    )

    assert isinstance(result, Success)
    assert result.data == created


def test_a_non_member_cannot_load_an_input() -> None:
    inputs = InMemoryPlayerInputStore()
    created = stored(inputs)

    result = LoadPlayerInput(RunReader(run()), inputs).apply(
        LoadPlayerInputRequest(RUN_ID, *STRANGER, created.input_id)
    )

    assert isinstance(result, Failure)
    assert isinstance(result.error, RunAccessDenied)


def test_an_unknown_input_or_run_is_not_found() -> None:
    inputs = InMemoryPlayerInputStore()
    request = LoadPlayerInputRequest(RUN_ID, INITIATOR.issuer, INITIATOR.subject, sid("nope"))

    unknown_input = LoadPlayerInput(RunReader(run()), inputs).apply(request)
    unknown_run = LoadPlayerInput(RunReader(None), inputs).apply(request)

    assert isinstance(unknown_input.error, RunNotFound)
    assert isinstance(unknown_run.error, RunNotFound)


def test_the_open_input_is_the_pending_or_failed_one_or_none() -> None:
    inputs = InMemoryPlayerInputStore()
    load = LoadOpenPlayerInput(RunReader(run()), inputs)
    request = LoadOpenPlayerInputRequest(RUN_ID, INITIATOR.issuer, INITIATOR.subject)
    assert load.apply(request) == Success(None)

    created = stored(inputs)
    assert load.apply(request).data.input_id == created.input_id

    inputs.mark_failed(RUN_ID, created.input_id, PlayerInputFailure("model_failure", "x"))
    assert load.apply(request).data.status is PlayerInputStatus.FAILED


def test_the_open_input_is_hidden_from_non_members() -> None:
    inputs = InMemoryPlayerInputStore()
    stored(inputs)

    result = LoadOpenPlayerInput(RunReader(run()), inputs).apply(
        LoadOpenPlayerInputRequest(RUN_ID, *STRANGER)
    )

    assert isinstance(result.error, RunAccessDenied)


def test_interrupting_fails_every_pending_input_as_interrupted() -> None:
    inputs = InMemoryPlayerInputStore()
    created = stored(inputs)

    result = InterruptPendingTurns(inputs).apply(InterruptPendingTurnsRequest())

    assert result == Success(1)
    after = inputs.get(RUN_ID, created.input_id)
    assert after.status is PlayerInputStatus.FAILED
    assert after.failure.kind == INTERRUPTED == "interrupted"
    assert after.failure.message == "Durch Neustart des Backends abgebrochen"
    assert InterruptPendingTurns(inputs).apply(InterruptPendingTurnsRequest()) == Success(0)
