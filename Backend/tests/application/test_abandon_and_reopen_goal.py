from __future__ import annotations

import pytest

from story_game.application import Failure, Success
from story_game.application.game_state import (
    RunAccessDenied,
    RunConflict,
    RunTurnInProgress,
)
from story_game.application.main_quest.abandon_goal import AbandonGoal
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.goal_access import GoalRequest
from story_game.application.main_quest.reopen_goal import ReopenGoal
from story_game.domain import (
    GoalStage,
    GoalStageEntry,
    GoalStatus,
    StateRevision,
    StorySequence,
)
from tests.application.goal_store_double import STRANGER, GoalStore, quest
from tests.application.test_play_story_turn import INITIATOR, RUN_ID
from tests.ids import sid


def request(store, goal="g-main", initiator=INITIATOR, base=None):
    return GoalRequest(
        RUN_ID, initiator, sid(goal), base or store.state.revision
    )


def abandon(store, **options):
    return AbandonGoal(store, store, store).apply(request(store, **options))


def reopen(store, **options):
    return ReopenGoal(store, store, store).apply(request(store, **options))


def test_abandoning_ends_the_open_quest_with_the_latest_turn() -> None:
    store = GoalStore(quest(), turns=3)

    result = abandon(store)

    assert isinstance(result, Success), result
    (goal,) = result.data.world.goals
    assert (goal.status, goal.ended_at) == (GoalStatus.ABANDONED, StorySequence(3))
    assert result.data.revision == StateRevision(2)


def test_abandoning_before_the_first_turn_counts_as_turn_one() -> None:
    result = abandon(GoalStore(quest(), turns=0))

    assert result.data.world.goals[0].ended_at == StorySequence(1)


@pytest.mark.parametrize(
    "status", [GoalStatus.COMPLETED, GoalStatus.FAILED, GoalStatus.ABANDONED]
)
def test_reopening_makes_an_ended_goal_open_again(status) -> None:
    store = GoalStore(quest(status))

    result = reopen(store)

    assert isinstance(result, Success), result
    (goal,) = result.data.world.goals
    assert (goal.status, goal.ended_at) == (GoalStatus.OPEN, None)


def _rejected(result, store, expected) -> None:
    assert isinstance(result, Failure), result
    assert store.commits == 0
    if isinstance(expected, GoalErrorKind):
        assert isinstance(result.error, GoalError)
        assert result.error.kind is expected
    else:
        assert isinstance(result.error, expected), result.error


@pytest.mark.parametrize("act", [abandon, reopen])
def test_both_reject_what_they_cannot_touch(act) -> None:
    status = GoalStatus.OPEN if act is abandon else GoalStatus.COMPLETED

    store = GoalStore(quest(status))
    _rejected(act(store, goal="ghost"), store, GoalErrorKind.GOAL_NOT_FOUND)

    store = GoalStore(quest(status), quests_enabled=False)
    _rejected(act(store), store, GoalErrorKind.QUESTS_DISABLED)

    store = GoalStore(quest(status))
    _rejected(act(store, initiator=STRANGER), store, RunAccessDenied)

    store = GoalStore(quest(status))
    _rejected(act(store, base=StateRevision(9)), store, RunConflict)

    store = GoalStore(quest(status))
    store.turn_running = True
    _rejected(act(store), store, RunTurnInProgress)


def test_only_an_open_goal_can_be_abandoned() -> None:
    store = GoalStore(quest(GoalStatus.COMPLETED))

    _rejected(abandon(store), store, GoalErrorKind.GOAL_NOT_OPEN)


def test_an_open_goal_cannot_be_reopened() -> None:
    store = GoalStore(quest())

    _rejected(reopen(store), store, GoalErrorKind.GOAL_NOT_ENDED)


def test_no_main_quest_is_reopened_while_another_one_is_open() -> None:
    store = GoalStore(quest(GoalStatus.COMPLETED), quest(name="g-new"))

    _rejected(reopen(store), store, GoalErrorKind.MAIN_QUEST_ALREADY_OPEN)


def test_reopening_takes_back_what_was_counted_last() -> None:
    stages = (
        GoalStage("Aufträge", 2, (_counted("Zaun", 1), _counted("Dach", 3))),
        GoalStage("Geleit", 1, (_counted("Zusage", 2),)),
    )
    store = GoalStore(quest(GoalStatus.COMPLETED, stages=stages), turns=3)

    result = reopen(store)

    assert isinstance(result, Success), result
    first, second = result.data.world.goals[0].stages
    assert [entry.name for entry in first.entries] == ["Zaun"]
    assert [entry.name for entry in second.entries] == ["Zusage"]


def test_of_two_entries_of_the_same_turn_the_last_stage_loses_its_own() -> None:
    stages = (
        GoalStage("Aufträge", 1, (_counted("Zaun", 1),)),
        GoalStage("Geleit", 1, (_counted("Zusage", 1),)),
    )
    store = GoalStore(quest(GoalStatus.COMPLETED, stages=stages))

    (goal,) = reopen(store).data.world.goals

    assert [len(stage.entries) for stage in goal.stages] == [1, 0]


@pytest.mark.parametrize("status", [GoalStatus.FAILED, GoalStatus.ABANDONED])
def test_reopening_a_quest_that_was_not_completed_keeps_everything(status) -> None:
    stages = (GoalStage("Aufträge", 2, (_counted("Zaun", 1),)),)
    store = GoalStore(quest(status, stages=stages))

    (goal,) = reopen(store).data.world.goals

    assert goal.stages == stages


def _counted(name: str, turn: int) -> GoalStageEntry:
    return GoalStageEntry(name, StorySequence(turn))
