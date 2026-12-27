"""The user changes the stages of an open goal, or removes a counted entry."""

from __future__ import annotations

import pytest

from story_game.application import Failure, Success
from story_game.application.main_quest.change_goal_stages import (
    ChangeGoalStages,
    ChangeGoalStagesRequest,
    StageEdit,
)
from story_game.application.main_quest.errors import GoalErrorKind
from story_game.application.main_quest.remove_goal_entry import (
    RemoveGoalEntry,
    RemoveGoalEntryRequest,
)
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


def _entry(name: str) -> GoalStageEntry:
    return GoalStageEntry(name, StorySequence(1))


STAGES = (
    GoalStage("Aufträge", 3, (_entry("Zaun"), _entry("Dach"))),
    GoalStage("Geleit", 1),
)


def _store(**changes) -> GoalStore:
    return GoalStore(quest(stages=STAGES, **changes))


def change(store, *stages, initiator=INITIATOR, goal="g-main", base=None):
    return ChangeGoalStages(store, store, store).apply(
        ChangeGoalStagesRequest(
            RUN_ID, initiator, sid(goal), base or store.state.revision, stages
        )
    )


def remove(store, stage: int, entry: int):
    return RemoveGoalEntry(store, store, store).apply(
        RemoveGoalEntryRequest(
            RUN_ID, INITIATOR, sid("g-main"), store.state.revision, stage, entry
        )
    )


def test_all_stages_are_replaced_and_a_kept_one_keeps_its_entries() -> None:
    store = _store()

    result = change(
        store, StageEdit("Neues Ziel", 2, None), StageEdit("Kleine Aufträge", 4, 0)
    )

    assert isinstance(result, Success), result
    (goal,) = result.data.world.goals
    assert goal.stages == (
        GoalStage("Neues Ziel", 2),
        GoalStage("Kleine Aufträge", 4, (_entry("Zaun"), _entry("Dach"))),
    )
    assert (goal.title, goal.status) == ("Finde den Geheimgang", GoalStatus.OPEN)
    assert result.data.revision == StateRevision(2)


def _refused(result, store, kind: GoalErrorKind) -> None:
    assert isinstance(result, Failure), result
    assert result.error.kind is kind
    assert store.commits == 0


@pytest.mark.parametrize(
    "stages",
    [
        (),
        tuple(StageEdit(f"E{n}", 1, None) for n in range(4)),
        (StageEdit("  ", 1, None),),
        (StageEdit("x", 0, None),),
        (StageEdit("x", 6, None),),
        (StageEdit("x", 3, 2),),
        (StageEdit("x", 3, -1),),
        (StageEdit("x", 3, 0), StageEdit("y", 3, 0)),
        (StageEdit("x", 1, 0),),
    ],
    ids=[
        "none", "four", "blank", "zero", "six", "unknown", "negative",
        "twice", "fewer-than-counted",
    ],
)
def test_impossible_stages_are_refused(stages) -> None:
    store = _store()

    _refused(change(store, *stages), store, GoalErrorKind.GOAL_STAGES_INVALID)


@pytest.mark.parametrize(
    "stages",
    [(StageEdit("Aufträge", 2, 0),), (StageEdit("A", 2, 0), StageEdit("B", 1, None))],
)
def test_the_user_cannot_complete_the_quest_by_changing_stages(stages) -> None:
    store = _store()

    result = change(store, *stages)

    if len(stages) == 1:
        _refused(result, store, GoalErrorKind.GOAL_STAGES_COMPLETE)
    else:
        assert isinstance(result, Success), result


def test_an_entry_is_removed_by_position() -> None:
    store = _store()

    result = remove(store, 0, 0)

    assert isinstance(result, Success), result
    assert result.data.world.goals[0].stages[0].entries == (_entry("Dach"),)


@pytest.mark.parametrize(("stage", "entry"), [(0, 2), (1, 0), (2, 0), (-1, 0), (0, -1)])
def test_a_missing_entry_is_not_found(stage: int, entry: int) -> None:
    store = _store()

    _refused(remove(store, stage, entry), store, GoalErrorKind.GOAL_ENTRY_NOT_FOUND)


def test_only_an_open_goal_can_be_changed() -> None:
    store = _store(status=GoalStatus.ABANDONED)

    _refused(change(store, StageEdit("x", 1, None)), store, GoalErrorKind.GOAL_NOT_OPEN)
    _refused(remove(store, 0, 0), store, GoalErrorKind.GOAL_NOT_OPEN)


def test_the_same_checks_as_for_every_goal_action_apply() -> None:
    edit = StageEdit("x", 1, None)
    _refused(
        change(_store(), edit, goal="ghost"), _store(), GoalErrorKind.GOAL_NOT_FOUND
    )
    store = GoalStore(quest(stages=STAGES), quests_enabled=False)
    _refused(change(store, edit), store, GoalErrorKind.QUESTS_DISABLED)
    assert isinstance(change(_store(), edit, initiator=STRANGER), Failure)
    assert isinstance(change(_store(), edit, base=StateRevision(9)), Failure)
    store = _store()
    store.turn_running = True
    assert isinstance(change(store, edit), Failure)
    assert store.commits == 0
