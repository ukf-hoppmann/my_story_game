"""Counting what a check names: one function for the turn and the recheck."""

from __future__ import annotations

import pytest

from story_game.application.main_quest.count_achieved import judge_check
from story_game.application.main_quest.models import Achieved, MainQuestCheck
from story_game.domain import (
    GoalStage,
    GoalStageEntry,
    GoalStatus,
    InvariantCode,
    StorySequence,
)
from tests.ids import sid

TURN = StorySequence(4)
ERRANDS = GoalStage("Kleine Aufträge", 3, (GoalStageEntry("Zaun repariert", StorySequence(1)),))
ESCORT = GoalStage("Großer Auftrag", 1)
STAGES = (ERRANDS, ESCORT)


def named(stage="s1", name="Dach gedeckt", quote="Er ist dicht.", counted_at=None):
    return Achieved(quote, stage, name, counted_at)


def judge(*achieved, failed=False, quote=None, one_per_stage=True, stages=STAGES):
    check = MainQuestCheck(sid("q"), achieved, failed, quote)
    return judge_check(stages, check, TURN, one_per_stage)


def names(result):
    return [[entry.name for entry in stage.entries] for stage in result.stages]


def test_an_achievement_is_counted_in_this_turn() -> None:
    result = judge(named())

    assert result.stages[0].entries[1] == GoalStageEntry("Dach gedeckt", TURN)
    (counted,) = result.counted
    assert (counted.index, counted.stage, counted.quote) == (0, 0, "Er ist dicht.")
    assert (result.status, result.rejected) == (None, ())


def test_its_own_turn_wins_over_the_current_one() -> None:
    result = judge(named(counted_at=StorySequence(2)))

    assert result.stages[0].entries[1].counted_at == StorySequence(2)


@pytest.mark.parametrize(
    ("item", "code"),
    [
        (named(stage="s3"), InvariantCode.GOAL_STAGE_UNKNOWN),
        (named(stage="s0"), InvariantCode.GOAL_STAGE_UNKNOWN),
        (named(stage="erste"), InvariantCode.GOAL_STAGE_UNKNOWN),
        (named(stage="s²"), InvariantCode.GOAL_STAGE_UNKNOWN),
        (named(stage="s" + "1" * 5000), InvariantCode.GOAL_STAGE_UNKNOWN),
        (named(quote=None), InvariantCode.GOAL_ENTRY_WITHOUT_QUOTE),
        (named(name="  zaun REPARIERT "), InvariantCode.GOAL_ENTRY_DUPLICATE),
        (named(name=" "), InvariantCode.GOAL_STAGES_INVALID),
    ],
)
def test_an_unusable_entry_is_dropped_with_its_reason(item, code) -> None:
    result = judge(item)

    assert result.rejected == ((0, code),)
    assert result.stages == STAGES


def test_the_stage_code_ignores_case_and_blanks() -> None:
    assert judge(named(stage=" S2 ", name="Geleit")).stages[1].full


def test_a_full_stage_takes_no_more() -> None:
    full = (GoalStage("A", 1, (GoalStageEntry("x", TURN),)), ESCORT)

    result = judge(named(), stages=full)

    assert result.rejected == ((0, InvariantCode.GOAL_STAGE_FULL),)


def test_in_a_turn_one_stage_counts_once_and_the_first_usable_entry_wins() -> None:
    result = judge(
        named(quote=None), named(name="Dach"), named(name="Brunnen"), named("s2", "Geleit")
    )

    assert names(result) == [["Zaun repariert", "Dach"], ["Geleit"]]
    assert result.rejected == (
        (0, InvariantCode.GOAL_ENTRY_WITHOUT_QUOTE),
        (2, InvariantCode.GOAL_ENTRY_DUPLICATE),
    )


def test_a_recheck_counts_several_per_stage_up_to_the_target() -> None:
    result = judge(
        named(name="Dach"), named(name="Brunnen"), named(name="Stall"), one_per_stage=False
    )

    assert names(result)[0] == ["Zaun repariert", "Dach", "Brunnen"]
    assert result.rejected == ((2, InvariantCode.GOAL_STAGE_FULL),)


def test_the_quest_is_completed_with_the_last_stage_only() -> None:
    assert judge(named("s2", "Geleit")).status is None

    result = judge(named(name="Dach"), named(name="Brunnen"), named("s2", "Geleit"),
                   one_per_stage=False)

    assert result.status is GoalStatus.COMPLETED


def test_a_failure_of_the_completing_answer_is_dropped() -> None:
    simple = (GoalStage("A"),)

    result = judge(named(), failed=True, quote="Zu spät.", stages=simple)

    assert result.status is GoalStatus.COMPLETED
    assert result.end_code is InvariantCode.GOAL_COMPLETION_INVALID


def test_a_failure_needs_a_quote_and_keeps_what_was_counted() -> None:
    without = judge(failed=True)
    assert (without.status, without.end_code) == (
        None,
        InvariantCode.GOAL_END_WITHOUT_QUOTE,
    )

    failed = judge(named(), failed=True, quote="Zu spät.")
    assert (failed.status, failed.end_code) == (GoalStatus.FAILED, None)
    assert len(failed.stages[0].entries) == 2
