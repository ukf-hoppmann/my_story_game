"""When the summary runs next to the extraction, and what the limit does to a turn."""

from __future__ import annotations

import threading

import pytest

from story_game.application import Failure, Success
from story_game.application.llm import (
    LLMError,
    LLMErrorKind,
    StorySummaryText,
    TurnChangeCandidate,
)
from story_game.utils.logging import log_context
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.test_play_story_turn import request, workflow
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from tests.application.world_tracking_double import FixedWorldTrackingPolicy

UNAVAILABLE = Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg"))


class Calls:
    """Both model ports after the narration in one, with what ran when."""

    def __init__(self, *, together: int = 0, extraction=None, summary=None) -> None:
        self.events: list[str] = []
        self.most_at_once = 0
        self.contexts: list[object] = []
        self._extraction = extraction or Success(TurnChangeCandidate())
        self._summary = summary or Success(StorySummaryText("Kurz gefasst."))
        self._running = 0
        self._lock = threading.Lock()
        self._barrier = threading.Barrier(together) if together else None

    def extract(self, call):
        return self._run("extraction", self._extraction)

    def summarize(self, call):
        return self._run("summary", self._summary)

    def _run(self, name: str, result):
        with self._lock:
            self.events.append(f"{name} start")
            self.contexts.append(log_context.current().get("run_id"))
            self._running += 1
            self.most_at_once = max(self.most_at_once, self._running)
        if self._barrier is not None:
            self._barrier.wait(timeout=5)
        with self._lock:
            self._running -= 1
            self.events.append(f"{name} end")
        return result


def play(calls: Calls, *, parts: int = 3, limit: int, alongside: bool, **options):
    operation, store = workflow(
        extraction_port=calls,
        summary_port=calls,
        extraction_parts=parts,
        turn_schedule=FixedTurnSchedulePolicy(limit, alongside),
        **options,
    )
    return operation.apply(request()), store


def test_with_enough_slots_all_extraction_parts_and_the_summary_run_together() -> None:
    calls = Calls(together=4)

    with log_context.bind(run_id="r-1"):
        result, store = play(calls, limit=4, alongside=True)

    assert isinstance(result, Success), result
    assert calls.most_at_once == 4
    assert calls.contexts == ["r-1"] * 4
    assert store.committed.new_summary_segment.text == "Kurz gefasst."


def test_with_two_slots_the_extraction_goes_first_and_the_summary_fills_the_gap() -> None:
    calls = Calls(together=2)

    result, _ = play(calls, limit=2, alongside=True)

    assert isinstance(result, Success), result
    assert calls.most_at_once == 2
    starts = [event for event in calls.events if event.endswith("start")]
    # The third part and the summary start together, in either order.
    assert starts[:2] == ["extraction start"] * 2
    assert sorted(starts[2:]) == ["extraction start", "summary start"]


@pytest.mark.parametrize("alongside", [True, False])
def test_with_one_slot_everything_runs_one_after_the_other(alongside: bool) -> None:
    calls = Calls()

    result, _ = play(calls, limit=1, alongside=alongside)

    assert isinstance(result, Success), result
    assert calls.events == ["extraction start", "extraction end"] * 3 + [
        "summary start",
        "summary end",
    ]


def test_the_summary_can_wait_for_an_extraction_that_runs_in_parallel() -> None:
    calls = Calls()
    parts = threading.Barrier(3)
    extract = calls.extract
    calls.extract = lambda call: (parts.wait(timeout=5), extract(call))[1]  # type: ignore[method-assign]

    result, _ = play(calls, limit=3, alongside=False)

    assert isinstance(result, Success), result
    assert calls.events[-2:] == ["summary start", "summary end"]
    assert calls.events[:-2].count("extraction end") == 3


def test_a_failed_summary_alongside_does_not_abort_the_turn() -> None:
    result, store = play(Calls(summary=UNAVAILABLE), limit=3, alongside=True)

    assert isinstance(result, Success), result
    assert result.data.summary_failure is not None
    assert store.committed.new_summary_segment is None


@pytest.mark.parametrize("alongside", [True, False])
def test_a_failed_extraction_fails_the_turn_whatever_the_summary_does(alongside: bool) -> None:
    result, store = play(Calls(extraction=UNAVAILABLE), limit=3, alongside=alongside)

    assert isinstance(result, Failure)
    assert store.committed is None


def test_a_failed_extraction_costs_no_summary_call_when_it_waits() -> None:
    calls = Calls(extraction=UNAVAILABLE)

    play(calls, limit=3, alongside=False)

    assert "summary start" not in calls.events


def test_a_programming_error_in_the_summary_stays_visible() -> None:
    calls = Calls()

    def broken(call):
        raise RuntimeError("defekt")

    calls.summarize = broken  # type: ignore[method-assign]

    with pytest.raises(RuntimeError, match="defekt"):
        play(calls, limit=3, alongside=True)


def test_without_world_tracking_the_summary_runs_alone() -> None:
    calls = Calls()

    result, store = play(
        calls, limit=3, alongside=True, world_tracking=FixedWorldTrackingPolicy(False)
    )

    assert isinstance(result, Success), result
    assert calls.events == ["summary start", "summary end"]
    assert store.committed.new_summary_segment is not None


def test_the_schedule_of_a_turn_is_traced() -> None:
    diagnostics = FakeDiagnosticsLog()
    operation, _ = workflow(turn_schedule=FixedTurnSchedulePolicy(2, False))
    operation._diagnostics = diagnostics

    operation.apply(request())

    (traced,) = [f for step, f in diagnostics.traced if step == "play_story_turn.schedule"]
    assert traced == {"max_parallel_calls": 2, "summary_alongside_extraction": False}
