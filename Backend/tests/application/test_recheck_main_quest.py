from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Failure, Success
from story_game.application.game_state import (
    RunAccessDenied,
    RunConflict,
    RunTurnInProgress,
)
from story_game.application.llm import (
    LLMError,
    LLMErrorKind,
    MainQuestAchievement,
    MainQuestOutcome,
    MainQuestVerdict,
)
from story_game.application.main_quest.errors import GoalError, GoalErrorKind
from story_game.application.main_quest.goal_access import GoalRequest
from story_game.application.main_quest.recheck_main_quest import RecheckMainQuest
from story_game.application.player_input import NewPlayerInput
from story_game.application.story_turn_errors import StoryTurnError
from story_game.application.world_approval.approve_goals import ApproveGoals
from story_game.domain import GoalStage, GoalStatus, StateRevision, StorySequence
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.goal_store_double import STRANGER, GoalStore, quest
from tests.application.main_quest_double import (
    COMPLETED,
    OPEN,
    ScriptedPort,
    check_operation,
)
from tests.application.player_input_double import InMemoryPlayerInputStore
from tests.application.test_play_story_turn import INITIATOR, RUN_ID
from tests.application.world_tracking_double import FixedWorldTrackingPolicy
from tests.ids import sid

UNAVAILABLE = Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg"))


def recheck(
    store, port=None, *, tracking=True, pending=False, goal="g-main",
    initiator=INITIATOR, base=None,
):
    inputs = InMemoryPlayerInputStore()
    if pending:
        inputs.create_pending(
            NewPlayerInput(
                sid("input"), RUN_ID, INITIATOR.issuer, INITIATOR.subject, "Los."
            )
        )
    return RecheckMainQuest(
        store,
        store,
        store,
        inputs,
        FixedWorldTrackingPolicy(tracking),
        check_operation(port or ScriptedPort(Success(OPEN))),
        ApproveGoals(diagnostics=FakeDiagnosticsLog()),
    ).apply(
        GoalRequest(RUN_ID, initiator, sid(goal), base or store.state.revision)
    )


def test_an_end_with_a_quote_is_stored_with_the_latest_turn() -> None:
    store = GoalStore(quest(), turns=3)

    result = recheck(store, ScriptedPort(Success(COMPLETED)))

    assert isinstance(result, Success), result
    assert result.data.outcome is MainQuestOutcome.COMPLETED
    assert result.data.quote == "Du stehst im Geheimgang."
    (goal,) = result.data.state.world.goals
    assert (goal.status, goal.ended_at) == (GoalStatus.COMPLETED, StorySequence(3))
    assert result.data.state.revision == StateRevision(2)
    assert store.commits == 1


def _named(name: str, quote: str) -> MainQuestAchievement:
    return MainQuestAchievement(quote, "s1", name)


def _counting(turns: int = 3, target: int = 3):
    stages = (GoalStage("Aufträge", target), GoalStage("Geleit", 1))
    return GoalStore(quest(stages=stages), turns=turns)


def test_it_counts_what_is_missing_and_stores_the_turn_of_each_quote() -> None:
    store = _counting()
    verdict = MainQuestVerdict(
        MainQuestOutcome.OPEN,
        achieved=(_named("Zaun", "  ZUG   2. "), _named("Dach", "Nirgends.")),
    )

    result = recheck(store, ScriptedPort(Success(verdict)))

    assert isinstance(result, Success), result
    assert (result.data.outcome, result.data.quote) == (MainQuestOutcome.OPEN, None)
    assert [(c.stage, c.name, c.turn) for c in result.data.counted] == [
        (0, "Zaun", 2),
        (0, "Dach", 3),
    ]
    assert result.data.counted[0].quote == "ZUG   2."
    assert result.data.state.revision == StateRevision(2)
    assert store.commits == 1


def test_it_ends_the_quest_when_everything_is_full() -> None:
    store = _counting(target=1)
    verdict = MainQuestVerdict(
        MainQuestOutcome.OPEN,
        achieved=(
            _named("Zaun", "Zug 1."),
            MainQuestAchievement("Zug 2.", "s2", "Zusage"),
        ),
    )

    result = recheck(store, ScriptedPort(Success(verdict)))

    assert isinstance(result, Success), result
    assert (result.data.outcome, result.data.quote) == (
        MainQuestOutcome.COMPLETED,
        "Zug 2.",
    )
    (goal,) = result.data.state.world.goals
    assert (goal.status, goal.ended_at) == (GoalStatus.COMPLETED, StorySequence(3))


@pytest.mark.parametrize(
    "verdict", [OPEN, MainQuestVerdict(MainQuestOutcome.FAILED)]
)
def test_open_and_an_end_without_a_quote_change_nothing(verdict) -> None:
    store = GoalStore(quest())

    result = recheck(store, ScriptedPort(Success(verdict)))

    assert isinstance(result, Success), result
    assert (result.data.outcome, result.data.quote) == (MainQuestOutcome.OPEN, None)
    assert result.data.state is store.state
    assert store.commits == 0


@pytest.mark.parametrize(
    ("turns", "started_at", "expected"),
    [
        (25, None, list(range(6, 26))),
        (25, 22, [23, 24, 25]),
        (3, None, [1, 2, 3]),
    ],
)
def test_it_reads_the_turns_since_the_quest_began(
    turns: int, started_at: int | None, expected: list[int]
) -> None:
    start = None if started_at is None else StorySequence(started_at)
    store = GoalStore(quest(started_at=start), turns=turns)
    port = ScriptedPort(Success(OPEN))

    recheck(store, port)

    assert port.calls[0].request.narrations == tuple(f"Zug {n}." for n in expected)
    assert port.calls[0].request.owners == ("Maren",)


def _rejected(store, expected, port=None, **options) -> None:
    port = port or ScriptedPort(Success(COMPLETED))

    result = recheck(store, port, **options)

    assert isinstance(result, Failure), result
    if isinstance(expected, GoalErrorKind):
        assert isinstance(result.error, GoalError), result.error
        assert result.error.kind is expected
    else:
        assert isinstance(result.error, expected), result.error
    assert port.calls == []
    assert store.commits == 0


def test_every_refusal_comes_before_the_model_call() -> None:
    _rejected(GoalStore(quest()), GoalErrorKind.GOAL_NOT_FOUND, goal="ghost")
    _rejected(GoalStore(quest(), quests_enabled=False), GoalErrorKind.QUESTS_DISABLED)
    _rejected(GoalStore(quest(GoalStatus.FAILED)), GoalErrorKind.GOAL_NOT_OPEN)
    _rejected(GoalStore(quest()), GoalErrorKind.WORLD_TRACKING_DISABLED, tracking=False)
    _rejected(GoalStore(quest(), turns=0), GoalErrorKind.NOTHING_TO_CHECK)
    _rejected(
        GoalStore(quest(started_at=StorySequence(2)), turns=2),
        GoalErrorKind.NOTHING_TO_CHECK,
    )
    _rejected(GoalStore(quest()), RunAccessDenied, initiator=STRANGER)
    _rejected(GoalStore(quest()), RunConflict, base=StateRevision(9))
    _rejected(GoalStore(quest()), RunTurnInProgress, pending=True)


def test_the_call_is_repeated_once_then_reported() -> None:
    store = GoalStore(quest())
    port = ScriptedPort(UNAVAILABLE, Success(COMPLETED))

    assert isinstance(recheck(store, port), Success)
    assert len(port.calls) == 2

    store = GoalStore(quest())
    port = ScriptedPort(UNAVAILABLE)

    result = recheck(store, port)

    assert isinstance(result, Failure)
    assert isinstance(result.error, StoryTurnError)
    assert (len(port.calls), store.commits) == (2, 0)


@pytest.mark.parametrize("verdict", [OPEN, COMPLETED])
def test_a_state_that_changed_during_the_call_is_a_conflict(verdict) -> None:
    store = GoalStore(quest())

    class ChangingPort(ScriptedPort):
        def check(self, call):
            store.state = replace(store.state, revision=store.state.revision.next())
            return super().check(call)

    result = recheck(store, ChangingPort(Success(verdict)))

    assert isinstance(result, Failure), result
    assert isinstance(result.error, RunConflict)
    assert store.commits == 0
