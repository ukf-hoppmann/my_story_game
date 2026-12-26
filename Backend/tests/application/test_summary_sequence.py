"""Summary segments across several turns: the chain stays gap-free."""

from __future__ import annotations

import threading

from story_game.application import Failure, Success
from story_game.application.llm import (
    LLMError,
    LLMErrorKind,
    StorySummaryText,
    TurnChangeCandidate,
)
from story_game.application.play_story_turn import PlayStoryTurnRequest
from tests.application import turn_context_world as w
from tests.application.test_play_story_turn import (
    INITIATOR,
    RUN_ID,
    FakeStore,
    run_with,
    workflow,
)
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from tests.ids import sid


class AdvancingStore(FakeStore):
    """Keeps the committed state, so the next turn builds on it."""

    def __init__(self) -> None:
        super().__init__(w.game_state((w.TAVERN,)), run_with())

    def commit_turn(self, request):
        self.state = super().commit_turn(request)
        return self.state


class ScriptedSummaryPort:
    """Succeeds except on the listed call numbers."""

    def __init__(self, failing: tuple[int, ...] = ()) -> None:
        self.failing = failing
        self.calls: list = []

    def summarize(self, call):
        self.calls.append(call)
        if len(self.calls) in self.failing:
            return Failure(LLMError(LLMErrorKind.TIMEOUT, "zu langsam", True))
        return Success(StorySummaryText(f"Absatz {len(self.calls)}"))


class Game:
    """Plays turn after turn on one store, with a changeable interval."""

    def __init__(self, summary: ScriptedSummaryPort, **options) -> None:
        self.store = AdvancingStore()
        self.summary = summary
        self._options = options
        self._ids = iter(f"generated-{number}" for number in range(1, 1000))
        self._turns = 0

    def play(self, interval: int):
        self._turns += 1
        input_id = sid(f"input-{self._turns}")
        operation, _ = workflow(
            summary_port=self.summary,
            summary_interval=interval,
            store=self.store,
            input_id=input_id,
            new_ids=self._ids,
            player_input=f"Zug {self._turns}",
            **self._options,
        )
        return operation.apply(PlayStoryTurnRequest(RUN_ID, INITIATOR, input_id))

    def play_all(self, *intervals: int) -> None:
        for interval in intervals:
            result = self.play(interval)
            assert isinstance(result, Success), result

    def segments(self) -> list[tuple[int, int]]:
        return [
            (segment.from_sequence.value, segment.through_sequence.value)
            for segment in self.store.state.story.summaries
        ]


def test_a_fixed_interval_without_failures_cuts_the_same_segments_as_before() -> None:
    game = Game(ScriptedSummaryPort())

    game.play_all(3, 3, 3, 3, 3, 3, 3)

    assert game.segments() == [(1, 3), (4, 6)]


def test_the_turn_after_a_failed_summary_catches_up() -> None:
    game = Game(ScriptedSummaryPort(failing=(2,)))

    game.play_all(1, 1, 1)

    assert game.segments() == [(1, 1), (2, 3)]
    assert [turn.player_input for turn in game.summary.calls[-1].request.turns] == [
        "Zug 2",
        "Zug 3",
    ]


def test_a_failed_summary_with_a_longer_interval_is_caught_up() -> None:
    game = Game(ScriptedSummaryPort(failing=(1,)))

    game.play_all(2, 2, 2, 2)

    assert game.segments() == [(1, 3)]


def test_a_longer_interval_in_a_running_game_keeps_the_turns_going() -> None:
    game = Game(ScriptedSummaryPort())

    game.play_all(1, 2, 2, 2)

    assert game.segments() == [(1, 1), (2, 3)]


def test_a_shorter_interval_in_a_running_game_takes_everything_open() -> None:
    game = Game(ScriptedSummaryPort())

    game.play_all(4, 4, 4, 2)

    assert game.segments() == [(1, 4)]


class OverlappingPorts(ScriptedSummaryPort):
    """Extraction and summary that each wait for the other to have started.

    A turn without a summary call runs its extraction alone.
    """

    def __init__(self, failing: tuple[int, ...] = ()) -> None:
        super().__init__(failing)
        self.due: set[int] = set()
        self.turn = 0
        self.overlapped: list[int] = []
        self._both = threading.Barrier(2)

    def extract(self, call):
        if self.turn in self.due:
            self._both.wait(timeout=5)
        return Success(TurnChangeCandidate())

    def summarize(self, call):
        self._both.wait(timeout=5)
        self.overlapped.append(self.turn)
        return super().summarize(call)


def _play_overlapping(ports: OverlappingPorts, interval: int, turns: int) -> Game:
    game = Game(
        ports, extraction_port=ports, turn_schedule=FixedTurnSchedulePolicy(2, True)
    )
    for number in range(1, turns + 1):
        ports.turn = number
        result = game.play(interval)
        assert isinstance(result, Success), result
        failed = result.data.summary_failure is not None
        assert failed == (number in ports.due and len(ports.calls) in ports.failing)
    return game


def test_a_summary_that_fails_next_to_the_extraction_is_caught_up_next_turn() -> None:
    ports = OverlappingPorts(failing=(1,))
    ports.due = {1, 2}

    game = _play_overlapping(ports, interval=1, turns=2)

    assert ports.overlapped == [1, 2]
    assert game.segments() == [(1, 2)]
    assert [turn.player_input for turn in ports.calls[-1].request.turns] == [
        "Zug 1",
        "Zug 2",
    ]


def test_a_window_over_several_turns_runs_next_to_the_extraction() -> None:
    ports = OverlappingPorts()
    ports.due = {3, 6}

    game = _play_overlapping(ports, interval=3, turns=6)

    assert ports.overlapped == [3, 6]
    assert game.segments() == [(1, 3), (4, 6)]
    assert [turn.player_input for turn in ports.calls[-1].request.turns] == [
        "Zug 4",
        "Zug 5",
        "Zug 6",
    ]
