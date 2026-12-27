"""The main quest inside one story turn: when it is asked, what it changes."""

from __future__ import annotations

import threading
from dataclasses import replace

import pytest

from story_game.application import Failure, Success
from story_game.application.llm import (
    LLMError,
    LLMErrorKind,
    MainQuestAchievement,
    MainQuestOutcome,
    MainQuestVerdict,
    StorySummaryText,
    TurnChangeCandidate,
)
from story_game.application.main_quest.follow_main_quest import FollowMainQuest
from story_game.application.story_turn_errors import (
    StoryTurnError,
    StoryTurnErrorKind,
)
from story_game.domain import GoalKind, GoalStatus, StorySequence
from tests.application import turn_context_world as w
from tests.application.main_quest_double import (
    NEXT_QUEST,
    OPEN,
    ScriptedPort,
    check_operation,
    derive_operation,
)
from tests.application.test_play_story_turn import NARRATION, request, workflow
from tests.application.turn_schedule_double import FixedTurnSchedulePolicy
from tests.application.world_tracking_double import FixedWorldTrackingPolicy

UNAVAILABLE = Failure(LLMError(LLMErrorKind.UNAVAILABLE, "weg"))
ENDED = Success(
    MainQuestVerdict(
        MainQuestOutcome.OPEN,
        achieved=(MainQuestAchievement(NARRATION, "s1", "Am Ziel"),),
    )
)


def play(check, derive, **options):
    operation, store = workflow(
        follow_main_quest=FollowMainQuest(
            check_operation(check), derive_operation(derive)
        ),
        **options,
    )
    return operation.apply(request()), store


def main_quests(result):
    return [g for g in result.data.state.world.goals if g.kind is GoalKind.MAIN]


def test_the_quest_ends_and_the_next_one_is_stored_with_the_turn() -> None:
    result, store = play(ScriptedPort(ENDED), ScriptedPort(Success(NEXT_QUEST)))

    assert isinstance(result, Success), result
    old, done, new = main_quests(result)
    assert (old.status, old.ended_at) == (GoalStatus.COMPLETED, StorySequence(2))
    assert done.id == w.goals()[1].id
    assert (new.title, new.status, new.started_at) == (
        NEXT_QUEST.title,
        GoalStatus.OPEN,
        StorySequence(2),
    )
    assert new.owner_entity_ids == (w.MAREN, w.ALMA, w.BRUDER)
    assert store.committed is not None


def test_the_calls_see_neither_the_new_input_nor_the_world() -> None:
    check, derive = ScriptedPort(ENDED), ScriptedPort(Success(NEXT_QUEST))

    play(check, derive, player_input="Ich nehme die ZEBRAKARTE.")

    for port in (check, derive):
        rendered = repr(port.calls[0].request)
        assert "ZEBRAKARTE" not in rendered
        assert "Wirtshaus (location)" not in rendered
        assert "Geheimgang." not in rendered.replace(w.goals()[0].description, "")
    assert derive.calls[0].request.narration == NARRATION
    assert "Maren sitzt am Feuer." in derive.calls[0].request.story_state


def test_calls_that_fail_twice_keep_the_turn_and_the_goals() -> None:
    check = ScriptedPort(UNAVAILABLE)
    derive = ScriptedPort(UNAVAILABLE)

    result, store = play(check, derive)

    assert isinstance(result, Success), result
    assert result.data.state.world.goals == w.goals()
    assert store.committed is not None
    assert (len(check.calls), len(derive.calls)) == (2, 0)


def test_a_derivation_that_fails_twice_keeps_the_end() -> None:
    derive = ScriptedPort(UNAVAILABLE)

    result, _ = play(ScriptedPort(ENDED), derive)

    assert isinstance(result, Success), result
    assert result.data.state.world.goal(w.goals()[0].id).status is GoalStatus.COMPLETED
    assert not [g for g in main_quests(result) if g.status is GoalStatus.OPEN]
    assert len(derive.calls) == 2


@pytest.mark.parametrize("switched_off", ["quests", "world_tracking"])
def test_without_quests_or_world_tracking_nothing_is_asked(switched_off: str) -> None:
    check, derive = ScriptedPort(ENDED), ScriptedPort(Success(NEXT_QUEST))
    options = {}
    if switched_off == "quests":
        state = w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")
        options["state"] = replace(
            state, configuration=replace(state.configuration, quests_enabled=False)
        )
    else:
        options["world_tracking"] = FixedWorldTrackingPolicy(False)

    result, _ = play(check, derive, **options)

    assert isinstance(result, Success), result
    assert result.data.state.world.goals == w.goals()
    assert (check.calls, derive.calls) == ([], [])


class Calls:
    """Every port after the narration, counting what runs at the same time."""

    def __init__(self, extraction=None) -> None:
        self.events: list[str] = []
        self.most_at_once = 0
        self._running = 0
        self._lock = threading.Lock()
        self._extraction = extraction or Success(TurnChangeCandidate())

    def extract(self, call):
        return self._run("extraction", self._extraction)

    def summarize(self, call):
        return self._run("summary", Success(StorySummaryText("Kurz.")))

    def check(self, call):
        return self._run("quest", Success(OPEN))

    def derive(self, call):
        return self._run("next", Success(NEXT_QUEST))

    def _run(self, name: str, result):
        with self._lock:
            self.events.append(f"{name} start")
            self._running += 1
            self.most_at_once = max(self.most_at_once, self._running)
        threading.Event().wait(0.02)
        with self._lock:
            self._running -= 1
            self.events.append(f"{name} end")
        return result


def play_calls(calls: Calls, *, limit: int, alongside: bool):
    return play(
        calls,
        calls,
        extraction_port=calls,
        summary_port=calls,
        extraction_parts=3,
        turn_schedule=FixedTurnSchedulePolicy(limit, alongside),
    )


@pytest.mark.parametrize("alongside", [True, False])
@pytest.mark.parametrize("limit", [1, 2, 3, 4])
def test_the_quest_call_keeps_to_the_limit(limit: int, alongside: bool) -> None:
    calls = Calls()

    result, _ = play_calls(calls, limit=limit, alongside=alongside)

    assert isinstance(result, Success), result
    assert calls.most_at_once <= limit
    starts = [event for event in calls.events if event.endswith(" start")]
    assert sorted(starts) == sorted(
        ["extraction start"] * 3 + ["quest start", "summary start"]
    )
    if not (alongside and limit > 1):
        # The summary waits for extraction and approval, so also for the quest.
        assert calls.events[-2:] == ["summary start", "summary end"]


def test_the_fifth_call_waits_for_a_free_slot() -> None:
    calls = Calls()

    play_calls(calls, limit=4, alongside=True)

    first_end = next(i for i, e in enumerate(calls.events) if e.endswith(" end"))
    assert calls.events.index("quest start") > first_end
    assert calls.most_at_once == 4


def test_a_failed_extraction_fails_the_turn_with_a_quest_call_under_way() -> None:
    result, store = play_calls(Calls(extraction=UNAVAILABLE), limit=3, alongside=True)

    assert isinstance(result, Failure)
    assert store.committed is None


def test_a_quest_call_that_still_waits_is_dropped_when_the_extraction_fails() -> None:
    class BrokenExtraction:
        def apply(self, request):
            return Failure(
                StoryTurnError(StoryTurnErrorKind.MODEL_FAILURE, "Extraktion weg.")
            )

    check, derive = ScriptedPort(ENDED), ScriptedPort(Success(NEXT_QUEST))
    operation, store = workflow(
        follow_main_quest=FollowMainQuest(
            check_operation(check), derive_operation(derive)
        )
    )
    operation._extract_changes = BrokenExtraction()

    result = operation.apply(request())

    assert isinstance(result, Failure)
    assert store.committed is None
    assert (check.calls, derive.calls) == ([], [])
