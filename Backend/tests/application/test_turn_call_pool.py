"""The shared limit and the order of the model calls after a narration."""

from __future__ import annotations

import threading

import pytest

from story_game.application.turn_call_pool import TurnCallPool
from story_game.utils.logging import log_context


class Recorder:
    """Calls that note when they start and how many run at the same time."""

    def __init__(self, together: int = 1) -> None:
        self.started: list[str] = []
        self.most_at_once = 0
        self._running = 0
        self._lock = threading.Lock()
        self._barrier = threading.Barrier(together)

    def call(self, name: str):
        def run() -> str:
            with self._lock:
                self.started.append(name)
                self._running += 1
                self.most_at_once = max(self.most_at_once, self._running)
            self._barrier.wait(timeout=5)
            with self._lock:
                self._running -= 1
            return name

        return run


@pytest.mark.parametrize("limit", [1, 2, 3])
def test_as_many_calls_as_the_limit_allows_run_at_once(limit: int) -> None:
    recorder = Recorder(together=limit)

    with TurnCallPool(limit) as pool:
        results = pool.run_all([recorder.call(name) for name in "abcdef"])

    assert results == list("abcdef")
    assert recorder.most_at_once == limit


def test_a_call_queued_behind_starts_after_the_calls_it_waits_for() -> None:
    recorder = Recorder()

    with TurnCallPool(1) as pool:
        behind = pool.queue_behind(recorder.call("behind"))
        pool.run_all([recorder.call("a"), recorder.call("b")])
        assert pool.result_of(behind) == "behind"

    assert recorder.started == ["a", "b", "behind"]


def test_a_call_queued_behind_takes_a_free_slot_while_the_others_still_run() -> None:
    together = threading.Barrier(2)

    def meet() -> str:
        together.wait(timeout=5)
        return "met"

    with TurnCallPool(2) as pool:
        behind = pool.queue_behind(meet)
        assert pool.run_all([meet]) == ["met"]
        assert pool.result_of(behind) == "met"


def test_asking_for_the_result_runs_a_call_nothing_was_queued_before() -> None:
    with TurnCallPool(1) as pool:
        behind = pool.queue_behind(lambda: "alone")
        assert pool.result_of(behind) == "alone"


def test_leaving_the_pool_drops_a_call_that_has_not_started() -> None:
    recorder = Recorder()

    with TurnCallPool(1) as pool:
        pool.queue_behind(recorder.call("behind"))

    assert recorder.started == []


def test_the_calls_keep_the_log_context_of_the_turn() -> None:
    def run_id() -> object:
        return log_context.current().get("run_id")

    with log_context.bind(run_id="r-1"), TurnCallPool(2) as pool:
        behind = pool.queue_behind(run_id)
        assert pool.run_all([run_id]) == ["r-1"]
        assert pool.result_of(behind) == "r-1"


def test_a_programming_error_in_a_call_stays_visible() -> None:
    def broken() -> None:
        raise RuntimeError("defekt")

    with TurnCallPool(2) as pool:
        behind = pool.queue_behind(broken)
        with pytest.raises(RuntimeError, match="defekt"):
            pool.result_of(behind)


def test_a_limit_below_one_is_rejected() -> None:
    with pytest.raises(ValueError):
        TurnCallPool(0)
