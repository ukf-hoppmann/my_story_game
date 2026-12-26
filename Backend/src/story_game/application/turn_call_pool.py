"""Run the model calls that follow one turn's narration under a shared limit."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from contextvars import copy_context
from typing import Generic, Self, TypeVar

ResultT = TypeVar("ResultT")


class QueuedCall(Generic[ResultT]):
    """A call held back until the calls it waits behind are queued."""

    __slots__ = ("call", "future")

    def __init__(self, call: Callable[[], ResultT]) -> None:
        self.call = call
        self.future: Future[ResultT] | None = None


class TurnCallPool:
    """At most ``limit`` calls at a time, started in the order they are queued.

    One pool belongs to one turn and is used from that turn's thread only. Each
    call gets a copy of its log context (run and input id). Leaving the pool
    waits for running calls and drops those that have not started.
    """

    def __init__(self, limit: int) -> None:
        if limit < 1:
            raise ValueError("limit muss mindestens 1 sein")
        self._executor = ThreadPoolExecutor(limit, thread_name_prefix="turn-call")
        self._behind: list[QueuedCall] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self._executor.shutdown(wait=True, cancel_futures=True)

    def run_all(self, calls: Sequence[Callable[[], ResultT]]) -> list[ResultT]:
        """Queue the calls, then what waits behind them, and return all results."""
        futures = [self._submit(call) for call in calls]
        self._queue_waiting()
        return [future.result() for future in futures]

    def queue_behind(self, call: Callable[[], ResultT]) -> QueuedCall[ResultT]:
        """Let the call take the first slot the next ``run_all`` leaves free."""
        queued = QueuedCall(call)
        self._behind.append(queued)
        return queued

    def result_of(self, queued: QueuedCall[ResultT]) -> ResultT:
        """Wait for a call from ``queue_behind``; it starts now if it still waits."""
        self._queue_waiting()
        assert queued.future is not None
        return queued.future.result()

    def _queue_waiting(self) -> None:
        for queued in self._behind:
            queued.future = self._submit(queued.call)
        self._behind.clear()

    def _submit(self, call: Callable[[], ResultT]) -> Future[ResultT]:
        return self._executor.submit(copy_context().run, call)


__all__ = ["QueuedCall", "TurnCallPool"]
