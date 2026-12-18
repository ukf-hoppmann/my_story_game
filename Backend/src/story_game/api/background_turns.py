"""Run accepted story turns in worker threads (one pool per process).

The backend runs with a single Uvicorn process, so an in-process pool and an
in-memory map of transient results are enough. Anything that must survive a
restart is in the database (the input's status); the transient results are
UI presentation data and simply missing afterwards.
"""

from __future__ import annotations

import logging
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from threading import Lock


from story_game.application.contracts import Success
from story_game.application.execute_story_turn import ExecuteStoryTurn
from story_game.application.play_story_turn import PlayStoryTurnRequest
from story_game.domain import StableId
from story_game.utils.logging import log_context

_logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class TransientTurnResult:
    """What a finished turn reports that is never persisted."""

    continuation_options: tuple[str, ...]
    proposed_change_count: int
    summary_failure_message: str | None


class BackgroundTurnRunner:
    def __init__(
        self,
        execute: ExecuteStoryTurn,
        *,
        max_workers: int = 8,
        keep_results: int = 200,
    ) -> None:
        if max_workers < 1 or keep_results < 1:
            raise ValueError("max_workers und keep_results müssen mindestens 1 sein")
        self._execute = execute
        self._keep_results = keep_results
        self._pool = ThreadPoolExecutor(max_workers, thread_name_prefix="story-turn")
        self._results: OrderedDict[StableId, TransientTurnResult] = OrderedDict()
        self._lock = Lock()

    def submit(self, request: PlayStoryTurnRequest) -> Future[None]:
        """Queue the turn of a stored ``pending`` input; returns at once."""
        return self._pool.submit(self._run, request)

    def result(self, input_id: StableId) -> TransientTurnResult | None:
        with self._lock:
            return self._results.get(input_id)

    def shutdown(self, *, wait: bool = True) -> None:
        self._pool.shutdown(wait=wait)

    def _run(self, request: PlayStoryTurnRequest) -> None:
        # Every log line of this worker thread (LLM calls, rejected proposals,
        # ...) carries the ids, so one turn can be followed through the log.
        with log_context.bind(
            run_id=str(request.run_id), input_id=str(request.input_id)
        ):
            self._run_bound(request)

    def _run_bound(self, request: PlayStoryTurnRequest) -> None:
        try:
            outcome = self._execute.apply(request)
        except Exception:
            # ExecuteStoryTurn already marked the input; a worker must not die.
            _logger.exception(
                "Der Zug der Eingabe %s ist unerwartet fehlgeschlagen", request.input_id
            )
            return
        if isinstance(outcome, Success):
            played = outcome.data
            self._remember(
                request.input_id,
                TransientTurnResult(
                    continuation_options=played.continuation_options,
                    proposed_change_count=(
                        0
                        if played.proposed_changes is None
                        else len(played.proposed_changes.changes)
                    ),
                    summary_failure_message=(
                        None
                        if played.summary_failure is None
                        else played.summary_failure.message
                    ),
                ),
            )

    def _remember(self, input_id: StableId, result: TransientTurnResult) -> None:
        with self._lock:
            self._results[input_id] = result
            while len(self._results) > self._keep_results:
                self._results.popitem(last=False)
