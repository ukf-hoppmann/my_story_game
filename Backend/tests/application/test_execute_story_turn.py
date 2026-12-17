from __future__ import annotations

import pytest

from story_game.application import Failure, Success
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.llm import LLMError, LLMErrorKind
from story_game.application.player_input import NewPlayerInput, PlayerInputStatus
from story_game.application.ports import GameStateStoreError
from tests.application.test_play_story_turn import (
    INITIATOR,
    INPUT_ID,
    RUN_ID,
    FakeStoryPort,
    request,
    workflow,
)


def executor(**kwargs):
    play, store = workflow(**kwargs)
    return ExecuteStoryTurn(play, store.inputs), store


def test_a_successful_turn_is_returned_and_its_input_is_done() -> None:
    execute, store = executor()

    result = execute.apply(request())

    assert isinstance(result, Success), result
    assert store.inputs.get(RUN_ID, INPUT_ID).status is PlayerInputStatus.DONE


def test_a_failed_turn_marks_its_input_failed_with_kind_and_message() -> None:
    failing = FakeStoryPort(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Server nicht erreichbar")))
    execute, store = executor(story_port=failing)

    result = execute.apply(request())

    assert isinstance(result, Failure)
    stored = store.inputs.get(RUN_ID, INPUT_ID)
    assert stored.status is PlayerInputStatus.FAILED
    assert stored.failure.kind == "model_failure"
    assert stored.failure.message == "Server nicht erreichbar"
    assert stored.failure.timeout_seconds is None
    assert store.committed is None


def test_a_model_timeout_keeps_the_configured_limit() -> None:
    timeout = FakeStoryPort(
        Failure(LLMError(LLMErrorKind.TIMEOUT, "Zeitlimit.", True, 600.0))
    )
    execute, store = executor(story_port=timeout)

    execute.apply(request())

    failure = store.inputs.get(RUN_ID, INPUT_ID).failure
    assert (failure.kind, failure.timeout_seconds) == ("model_timeout", 600.0)


def test_a_failed_input_no_longer_blocks_the_next_submission() -> None:
    failing = FakeStoryPort(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "x")))
    execute, store = executor(story_port=failing)
    execute.apply(request())

    store.inputs.create_pending(
        NewPlayerInput(
            INPUT_ID.__class__.new(), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Nochmal."
        )
    )


def test_an_unexpected_exception_marks_the_input_internal_error_and_stays_observable() -> None:
    class CrashingStoryPort(FakeStoryPort):
        def generate(self, call):
            raise RuntimeError("Programmierfehler")

    execute, store = executor(story_port=CrashingStoryPort())

    with pytest.raises(RuntimeError):
        execute.apply(request())

    stored = store.inputs.get(RUN_ID, INPUT_ID)
    assert stored.status is PlayerInputStatus.FAILED
    assert stored.failure.kind == "internal_error"


def test_a_store_failure_while_marking_does_not_mask_the_cause() -> None:
    failing = FakeStoryPort(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Modell weg")))
    execute, store = executor(story_port=failing)

    def broken(*args, **kwargs):
        raise GameStateStoreError("Datenbank weg")

    store.inputs.mark_failed = broken

    result = execute.apply(request())

    assert isinstance(result, Failure)
    assert result.error.message == "Modell weg"


def test_an_input_that_is_not_pending_is_left_as_it_is() -> None:
    from story_game.application.player_input import PlayerInputFailure

    execute, store = executor()
    store.inputs.mark_failed(RUN_ID, INPUT_ID, PlayerInputFailure("interrupted", "Neustart"))

    result = execute.apply(request())

    assert isinstance(result, Failure)
    assert store.inputs.get(RUN_ID, INPUT_ID).failure.kind == "interrupted"


def test_an_operation_failure_is_recorded_as_internal_error_with_its_detail() -> None:
    execute, store = executor()
    store.state_error = None
    store.load_state = lambda run_id, revision=None: (_ for _ in ()).throw(
        GameStateStoreError("Datenbank weg")
    )

    result = execute.apply(request())

    assert isinstance(result, Failure)
    failure = store.inputs.get(RUN_ID, INPUT_ID).failure
    assert failure.kind == "internal_error"
    assert "Datenbank weg" in failure.message
