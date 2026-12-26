"""Summary segments across several turns: the chain stays gap-free."""

from __future__ import annotations

from story_game.application import Failure, Success
from story_game.application.llm import LLMError, LLMErrorKind, StorySummaryText
from story_game.application.play_story_turn import PlayStoryTurnRequest
from tests.application import turn_context_world as w
from tests.application.test_play_story_turn import (
    INITIATOR,
    RUN_ID,
    FakeStore,
    run_with,
    workflow,
)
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

    def __init__(self, summary: ScriptedSummaryPort) -> None:
        self.store = AdvancingStore()
        self.summary = summary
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
