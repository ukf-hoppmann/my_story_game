"""Stages of a goal: what is counted, and when a goal is completed."""

from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.domain import (
    Goal,
    GoalKind,
    GoalStage,
    GoalStageEntry,
    GoalStatus,
    InvariantCode,
    StorySequence,
    ValidationError,
)
from tests.ids import sid

TURN = StorySequence(4)


def _entry(name: str = "Zaun repariert", turn: int = 2) -> GoalStageEntry:
    return GoalStageEntry(name, StorySequence(turn))


def _goal(**changes: object) -> Goal:
    values: dict[str, object] = {
        "id": sid("quest"),
        "kind": GoalKind.MAIN,
        "title": "Den Müller überzeugen",
        "description": "Er soll Vertrauen fassen.",
    }
    values.update(changes)
    return Goal(**values)  # type: ignore[arg-type]


def _code(build) -> InvariantCode:
    with pytest.raises(ValidationError) as caught:
        build()
    return caught.value.code


def test_a_goal_without_stages_has_one_stage_from_its_title() -> None:
    assert _goal().stages == (GoalStage("Den Müller überzeugen", 1),)


def test_a_completed_goal_without_stages_is_counted_at_its_end() -> None:
    goal = _goal(status=GoalStatus.COMPLETED, ended_at=TURN)

    assert goal.stages == (
        GoalStage(
            "Den Müller überzeugen", 1, (GoalStageEntry("Den Müller überzeugen", TURN),)
        ),
    )
    assert goal.stages_complete


def test_a_stage_knows_whether_it_is_full() -> None:
    stage = GoalStage("Aufträge erledigen", 2, (_entry(),))

    assert not stage.full
    assert replace(stage, entries=(_entry(), _entry("Dach gedeckt"))).full


@pytest.mark.parametrize(
    "build",
    [
        lambda: GoalStage("  ", 1),
        lambda: GoalStage("Text", 0),
        lambda: GoalStage("Text", 6),
        lambda: GoalStageEntry(" ", TURN),
        lambda: _goal(stages=tuple(GoalStage(f"Etappe {i}") for i in range(4))),
    ],
)
def test_invalid_stages_are_rejected(build) -> None:
    assert _code(build) is InvariantCode.GOAL_STAGES_INVALID


def test_a_stage_never_holds_more_entries_than_its_target() -> None:
    build = lambda: GoalStage("Text", 1, (_entry(), _entry("Dach gedeckt")))

    assert _code(build) is InvariantCode.GOAL_STAGE_FULL


def test_a_completed_goal_needs_every_stage_full() -> None:
    build = lambda: _goal(
        status=GoalStatus.COMPLETED,
        ended_at=TURN,
        stages=(GoalStage("A", 1, (_entry(),)), GoalStage("B", 1)),
    )

    assert _code(build) is InvariantCode.GOAL_COMPLETION_INVALID


@pytest.mark.parametrize(
    "status", [GoalStatus.OPEN, GoalStatus.FAILED, GoalStatus.ABANDONED]
)
def test_any_other_status_needs_a_stage_that_is_not_full(status: GoalStatus) -> None:
    build = lambda: _goal(
        status=status,
        ended_at=None if status is GoalStatus.OPEN else TURN,
        stages=(GoalStage("A", 1, (_entry(),)),),
    )

    assert _code(build) is InvariantCode.GOAL_COMPLETION_INVALID


def test_completing_a_goal_without_counting_is_rejected() -> None:
    goal = _goal()

    build = lambda: replace(goal, status=GoalStatus.COMPLETED, ended_at=TURN)

    assert _code(build) is InvariantCode.GOAL_COMPLETION_INVALID
