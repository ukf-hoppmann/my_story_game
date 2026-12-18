from __future__ import annotations

import threading

import pytest

from story_game.api.background_turns import BackgroundTurnRunner, TransientTurnResult
from story_game.application import Failure
from story_game.application.llm import LLMError, LLMErrorKind
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.player_input import PlayerInputStatus
from tests.application.test_play_story_turn import (
    CONTINUATION_OPTIONS,
    INPUT_ID,
    RUN_ID,
    FakeStoryPort,
    FakeSummaryPort,
    request,
    workflow,
)


def runner_for(**kwargs):
    play, store = workflow(**kwargs)
    return BackgroundTurnRunner(ExecuteStoryTurn(play, store.inputs)), store


def test_a_submitted_turn_runs_in_a_worker_thread_and_commits() -> None:
    threads: list[str] = []

    class SpyStoryPort(FakeStoryPort):
        def generate(self, call):
            threads.append(threading.current_thread().name)
            return super().generate(call)

    runner, store = runner_for(story_port=SpyStoryPort())

    runner.submit(request()).result(timeout=5)

    assert threads and threads[0] != threading.current_thread().name
    assert store.inputs.get(RUN_ID, INPUT_ID).status is PlayerInputStatus.DONE
    runner.shutdown()


def test_transient_results_are_kept_in_memory_per_input() -> None:
    runner, _ = runner_for(
        summary_port=FakeSummaryPort(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Summary weg."))),
        summary_interval=1,
    )

    runner.submit(request()).result(timeout=5)

    result = runner.result(INPUT_ID)
    assert result == TransientTurnResult(
        continuation_options=CONTINUATION_OPTIONS,
        proposed_change_count=0,
        summary_failure_message="Summary weg.",
    )
    runner.shutdown()


def test_a_failed_turn_leaves_no_transient_result_and_a_failed_input() -> None:
    runner, store = runner_for(
        story_port=FakeStoryPort(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg")))
    )

    runner.submit(request()).result(timeout=5)

    assert runner.result(INPUT_ID) is None
    assert store.inputs.get(RUN_ID, INPUT_ID).status is PlayerInputStatus.FAILED
    runner.shutdown()


def test_a_crashing_turn_is_contained_in_the_worker_and_marks_the_input() -> None:
    class CrashingStoryPort(FakeStoryPort):
        def generate(self, call):
            raise RuntimeError("Programmierfehler")

    runner, store = runner_for(story_port=CrashingStoryPort())

    runner.submit(request()).result(timeout=5)  # the exception does not escape

    assert store.inputs.get(RUN_ID, INPUT_ID).failure.kind == "internal_error"
    assert runner.result(INPUT_ID) is None
    runner.shutdown()


def test_only_the_newest_results_are_kept() -> None:
    play, store = workflow()
    runner = BackgroundTurnRunner(ExecuteStoryTurn(play, store.inputs), keep_results=1)
    runner._remember(INPUT_ID, TransientTurnResult((), 0, None))
    from tests.ids import sid

    runner._remember(sid("newer"), TransientTurnResult(("x",), 1, None))

    assert runner.result(INPUT_ID) is None
    assert runner.result(sid("newer")) is not None
    runner.shutdown()


def test_the_pool_size_must_be_positive() -> None:
    play, store = workflow()
    with pytest.raises(ValueError):
        BackgroundTurnRunner(ExecuteStoryTurn(play, store.inputs), max_workers=0)


def test_log_lines_of_a_background_turn_carry_run_and_input_id() -> None:
    import logging

    import structlog
    from structlog.testing import LogCapture

    from story_game.infrastructure.logging_config import merge_log_context

    capture = LogCapture()
    structlog.configure(
        processors=[merge_log_context, capture],
        wrapper_class=structlog.make_filtering_bound_logger(logging.DEBUG),
    )

    class LoggingStoryPort(FakeStoryPort):
        def generate(self, call):
            structlog.get_logger("test").info("inside_turn")
            return super().generate(call)

    runner, _ = runner_for(story_port=LoggingStoryPort())

    runner.submit(request()).result(timeout=5)
    structlog.get_logger("test").info("after_turn")

    inside = next(e for e in capture.entries if e["event"] == "inside_turn")
    assert inside["run_id"] == str(RUN_ID)
    assert inside["input_id"] == str(INPUT_ID)
    after = next(e for e in capture.entries if e["event"] == "after_turn")
    assert "run_id" not in after
    runner.shutdown()
