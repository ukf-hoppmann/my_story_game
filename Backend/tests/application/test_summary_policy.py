"""When a summary is due and which turns it covers, without any model."""

from __future__ import annotations

import pytest

from story_game.application.llm import SummarizedTurn
from story_game.application.story_summary import (
    StoredSummaryPolicy,
    StorySummarySetting,
    StorySummaryStoreError,
    plan_summary_window,
)
from story_game.domain import StorySequence, StorySummarySegment, StoryState
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.story_summary_double import InMemoryStorySummarySettingStore

NEW = SummarizedTurn("Neue Eingabe", "Neue Erzählung.")


def story_with(turn_count: int, *segments: tuple[int, int]) -> StoryState:
    turns = tuple(w.turn(number, f"Zug {number}.") for number in range(1, turn_count + 1))
    return StoryState(
        turns=turns,
        summaries=tuple(
            StorySummarySegment(
                StorySequence(start),
                StorySequence(end),
                "Absatz.",
                turns[end - 1].resulting_revision,
            )
            for start, end in segments
        ),
        current_turn_sequence=turn_count,
    )


def bounds(story: StoryState, interval: int) -> tuple[int, int] | None:
    window = plan_summary_window(story, NEW, interval)
    if window is None:
        return None
    return window.from_sequence.value, window.through_sequence.value


def narrations(story: StoryState, interval: int) -> list[str]:
    window = plan_summary_window(story, NEW, interval)
    assert window is not None
    return [turn.narration for turn in window.turns]


def test_the_first_turn_is_summarized_alone_at_interval_one() -> None:
    assert bounds(StoryState(), 1) == (1, 1)
    assert narrations(StoryState(), 1) == ["Neue Erzählung."]


def test_a_story_shorter_than_the_interval_is_not_due() -> None:
    assert bounds(story_with(2), 4) is None


def test_the_interval_counts_the_new_turn() -> None:
    assert bounds(story_with(3), 4) == (1, 4)
    assert narrations(story_with(3), 4) == ["Zug 1.", "Zug 2.", "Zug 3.", "Neue Erzählung."]


def test_the_window_starts_after_the_last_segment() -> None:
    assert bounds(story_with(4, (1, 2)), 3) == (3, 5)
    assert bounds(story_with(3, (1, 2)), 3) is None


def test_after_a_rewind_the_turns_without_segment_are_open() -> None:
    # A rewind archives the segment that reached past the target.
    assert bounds(story_with(5, (1, 2)), 2) == (3, 6)


def test_a_gap_left_by_a_failed_summary_is_closed() -> None:
    assert bounds(story_with(3, (1, 1)), 1) == (2, 4)


def test_a_changed_interval_still_connects_to_the_last_segment() -> None:
    assert bounds(story_with(1, (1, 1)), 2) is None
    assert bounds(story_with(2, (1, 1)), 2) == (2, 3)
    assert bounds(story_with(6, (1, 3)), 1) == (4, 7)


def test_twenty_open_turns_include_the_new_one() -> None:
    assert bounds(story_with(19), 1) == (1, 20)
    assert narrations(story_with(19), 1)[-1] == "Neue Erzählung."


def test_more_than_twenty_open_turns_are_cut_at_the_oldest_twenty() -> None:
    assert bounds(story_with(20), 1) == (1, 20)
    assert narrations(story_with(20), 1) == [f"Zug {number}." for number in range(1, 21)]
    assert bounds(story_with(21, (1, 20)), 1) == (21, 22)


def test_a_player_input_of_an_earlier_turn_reaches_the_window() -> None:
    window = plan_summary_window(story_with(1), NEW, 2)

    assert window is not None
    assert window.turns[0].player_input == "Eingabe 1"
    assert window.turns[1] == NEW


def policy(store: InMemoryStorySummarySettingStore, default: int = 3, diagnostics=None):
    return StoredSummaryPolicy(store, default, diagnostics or FakeDiagnosticsLog())


def test_the_default_applies_while_nothing_is_stored() -> None:
    subject = policy(InMemoryStorySummarySettingStore())

    assert subject.window(story_with(1), NEW) is None
    assert subject.window(story_with(2), NEW) is not None


def test_the_stored_interval_is_read_anew_for_every_turn() -> None:
    store = InMemoryStorySummarySettingStore(StorySummarySetting(5))
    subject = policy(store)

    assert subject.window(story_with(2), NEW) is None
    store.stored = StorySummarySetting(1)
    assert subject.window(story_with(2), NEW) is not None


def test_an_unreadable_setting_falls_back_to_the_default_and_is_logged() -> None:
    store = InMemoryStorySummarySettingStore(StorySummarySetting(1))
    store.fail_with = StorySummaryStoreError("weg")
    diagnostics = FakeDiagnosticsLog()
    subject = policy(store, 3, diagnostics)

    assert subject.window(story_with(1), NEW) is None
    assert subject.window(story_with(2), NEW) is not None
    assert [event.log_name() for event in diagnostics.recorded] == [
        "story_summary_setting_unavailable"
    ] * 2


def test_a_default_below_one_is_refused() -> None:
    with pytest.raises(ValueError):
        StoredSummaryPolicy(InMemoryStorySummarySettingStore(), 0)
