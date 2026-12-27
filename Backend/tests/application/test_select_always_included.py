from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Success
from story_game.application.select_always_included import (
    SelectAlwaysIncluded,
    SelectAlwaysIncludedRequest,
)
from story_game.application.llm import SummarizedTurn
from story_game.application.story_summary import plan_summary_window
from story_game.application.story_turn_context_models import (
    SelectionBudget,
    SelectionPriority,
)
from story_game.domain import GameState, StorySequence, StorySummarySegment
from tests.application import turn_context_world as w
from tests.ids import sid


def apply(request: SelectAlwaysIncludedRequest):
    result = SelectAlwaysIncluded().apply(request)
    assert isinstance(result, Success)
    return result.data


def test_frame_carries_summary_recent_turns_rules_and_configuration() -> None:
    state = w.game_state((w.TAVERN,), "Erster Zug.", "Zweiter Zug.", "Dritter Zug.")

    data = apply(SelectAlwaysIncludedRequest(state, (w.MAREN,), SelectionBudget()))

    assert data.summaries != ()
    assert [item.narration for item in data.recent_turns] == [
        "Zweiter Zug.",
        "Dritter Zug.",
    ]
    assert data.rules == w.rules()
    assert data.language == "de"
    assert data.perspective == "second_person"
    assert data.control_mode == "player"
    assert data.narrative_boundaries == ("Keine sexualisierte Gewalt",)


def test_recent_turns_follow_the_configured_budget_and_stay_in_order() -> None:
    state = w.game_state((w.TAVERN,), "Eins.", "Zwei.", "Drei.")

    data = apply(
        SelectAlwaysIncludedRequest(
            state, (w.MAREN,), SelectionBudget(recent_turn_count=1)
        )
    )

    assert [item.narration for item in data.recent_turns] == ["Drei."]


def test_only_the_last_k_summary_segments_reach_the_frame() -> None:
    from story_game.domain import StorySequence, StorySummarySegment

    state = w.game_state((w.TAVERN,), "Eins.", "Zwei.", "Drei.")
    extra_segments = (
        StorySummarySegment(
            StorySequence(1), StorySequence(1), "Segment eins.", state.revision
        ),
        StorySummarySegment(
            StorySequence(2), StorySequence(2), "Segment zwei.", state.revision
        ),
        StorySummarySegment(
            StorySequence(3), StorySequence(3), "Segment drei.", state.revision
        ),
    )
    from dataclasses import replace

    state = replace(state, story=replace(state.story, summaries=extra_segments))

    data = apply(
        SelectAlwaysIncludedRequest(
            state, (w.MAREN,), SelectionBudget(summary_segment_count=2)
        )
    )

    assert [segment.text for segment in data.summaries] == [
        "Segment zwei.",
        "Segment drei.",
    ]


def test_every_open_goal_belongs_to_the_frame() -> None:
    state = w.game_state()

    data = apply(SelectAlwaysIncludedRequest(state, (w.MAREN,), SelectionBudget()))

    assert [goal.id for goal in data.open_goals] == [sid("g-main"), sid("g-side")]


def test_the_owners_of_open_goals_belong_to_the_frame() -> None:
    data = apply(
        SelectAlwaysIncludedRequest(w.game_state(), (w.MAREN,), SelectionBudget())
    )

    assert [(item.entity_id, item.priority) for item in data.candidates] == [
        (w.MAREN, SelectionPriority.ALWAYS),
        (w.ALMA, SelectionPriority.ALWAYS),
        (w.BRUDER, SelectionPriority.ALWAYS),
    ]


def test_an_owner_that_is_no_longer_active_is_not_selected() -> None:
    state = w.game_state()
    entities = tuple(
        replace(entity, inactive_at=StorySequence(1))
        if entity.id == w.BRUDER
        else entity
        for entity in state.world.entities
    )
    state = replace(
        state,
        world=replace(state.world, entities=entities, links=()),
    )

    data = apply(SelectAlwaysIncludedRequest(state, (w.MAREN,), SelectionBudget()))

    assert w.BRUDER not in {item.entity_id for item in data.candidates}
    assert [goal.id for goal in data.open_goals] == [sid("g-main"), sid("g-side")]


def test_without_quests_no_goal_belongs_to_the_frame() -> None:
    state = w.game_state()
    state = replace(
        state, configuration=replace(state.configuration, quests_enabled=False)
    )

    data = apply(SelectAlwaysIncludedRequest(state, (w.MAREN,), SelectionBudget()))

    assert data.open_goals == ()
    assert [item.entity_id for item in data.candidates] == [w.MAREN]


def _without_goals(state: GameState) -> GameState:
    return replace(state, world=replace(state.world, goals=()))


def test_the_controlled_entity_is_always_present_even_when_never_named() -> None:
    state = _without_goals(w.game_state((w.TAVERN,), "Du betrittst den Raum."))

    data = apply(SelectAlwaysIncludedRequest(state, (w.MAREN,), SelectionBudget()))

    assert data.controlled_entities != ()
    assert data.controlled_entities[0].id == w.MAREN
    assert [candidate.entity_id for candidate in data.candidates] == [w.MAREN]
    assert data.candidates[0].priority is SelectionPriority.ALWAYS


def test_multiple_controlled_entities_are_all_present() -> None:
    state = _without_goals(w.game_state((w.TAVERN,), "Ihr betretet den Raum."))

    data = apply(
        SelectAlwaysIncludedRequest(state, (w.MAREN, w.ALMA), SelectionBudget())
    )

    assert {entity.id for entity in data.controlled_entities} == {w.MAREN, w.ALMA}
    assert {candidate.entity_id for candidate in data.candidates} == {w.MAREN, w.ALMA}


def test_without_a_controlled_entity_the_frame_stays_valid() -> None:
    state = _without_goals(w.game_state())

    data = apply(SelectAlwaysIncludedRequest(state, (), SelectionBudget()))

    assert data.controlled_entities == ()
    assert data.candidates == ()
    assert data.rules == w.rules()


def test_an_unknown_controlled_entity_is_a_visible_failure() -> None:
    from story_game.application import Failure
    from story_game.application.story_turn_context_errors import (
        ContextSelectionErrorKind,
    )

    result = SelectAlwaysIncluded().apply(
        SelectAlwaysIncludedRequest(w.game_state(), (sid("ghost"),), SelectionBudget())
    )

    assert isinstance(result, Failure)
    assert result.error.kind is ContextSelectionErrorKind.UNKNOWN_CONTROLLED_ENTITY


def played_state(turn_count: int, *covered_through: int) -> GameState:
    """A run with ``turn_count`` turns and summary segments up to each bound."""
    state = w.game_state(
        (w.TAVERN,), *(f"Zug {number}." for number in range(1, turn_count + 1))
    )
    segments = []
    previous = 0
    for through in covered_through:
        segments.append(
            StorySummarySegment(
                StorySequence(previous + 1),
                StorySequence(through),
                f"Absatz bis {through}.",
                state.revision,
            )
        )
        previous = through
    return replace(state, story=replace(state.story, summaries=tuple(segments)))


def recent_sequences(state: GameState, budget: SelectionBudget) -> list[int]:
    data = apply(SelectAlwaysIncludedRequest(state, (w.MAREN,), budget))
    return [turn.sequence.value for turn in data.recent_turns]


@pytest.mark.parametrize("interval", [1, 3, 5, 10])
def test_no_turn_newer_than_the_last_summary_is_missing(interval: int) -> None:
    covered: list[int] = []
    for turn_count in range(1, 36):
        state = played_state(turn_count, *covered)
        summarized = covered[-1] if covered else 0

        sent = recent_sequences(state, SelectionBudget())

        first = min(summarized + 1, max(turn_count - 1, 1))
        assert sent == list(range(first, turn_count + 1)), (turn_count, covered)

        # The segment that goes with the narrated turn, as a real turn plans it.
        window = plan_summary_window(
            state.story, SummarizedTurn(None, "Neu."), interval
        )
        if window is not None:
            covered.append(window.through_sequence.value)


def test_before_the_first_summary_every_turn_goes_verbatim() -> None:
    assert recent_sequences(played_state(6), SelectionBudget()) == [1, 2, 3, 4, 5, 6]


def test_a_backlog_of_failed_summaries_is_capped_at_the_latest_twenty() -> None:
    state = played_state(30, 3)

    assert recent_sequences(state, SelectionBudget()) == list(range(11, 31))


def test_without_a_minimum_only_the_open_turns_go_verbatim() -> None:
    budget = SelectionBudget(recent_turn_count=0)

    assert recent_sequences(played_state(5, 3), budget) == [4, 5]
    assert recent_sequences(played_state(5, 5), budget) == []


def test_the_upper_limit_has_to_be_positive() -> None:
    with pytest.raises(ValueError, match="max_recent_turn_count"):
        SelectionBudget(max_recent_turn_count=0)
