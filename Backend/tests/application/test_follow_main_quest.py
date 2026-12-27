from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from story_game.application import Failure, Success
from story_game.application.llm import (
    LLMError,
    LLMErrorKind,
    MainQuestOutcome,
    MainQuestVerdict,
)
from story_game.application.main_quest.follow_main_quest import (
    FollowMainQuest,
    FollowMainQuestRequest,
)
from story_game.application.main_quest.models import MainQuestCandidate, MainQuestEnd
from story_game.domain import GoalStatus, StoryInitialization, StorySequence
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.main_quest_double import (
    COMPLETED,
    NEXT_QUEST,
    OPEN,
    ScriptedPort,
    check_operation,
    derive_operation,
)
from tests.ids import sid

UNAVAILABLE = Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Weg."))


def follow(check, derive, diagnostics=None):
    diagnostics = diagnostics or FakeDiagnosticsLog()
    return FollowMainQuest(
        check_operation(check, diagnostics=diagnostics),
        derive_operation(derive, diagnostics=diagnostics),
        diagnostics,
    )


def state(*goals):
    game = w.game_state((w.TAVERN,), "Du betrittst den Raum.")
    story = replace(
        game.story,
        initialization=StoryInitialization(
            "Maren kommt in ein Wirtshaus.", "Es regnet.", datetime(2026, 1, 1, tzinfo=UTC)
        ),
    )
    return replace(game, story=story, world=replace(game.world, goals=goals))


def apply(operation, game) -> MainQuestCandidate:
    result = operation.apply(
        FollowMainQuestRequest(
            game, game.story.summaries, game.story.turns, "Der Gang stürzt ein."
        )
    )
    assert isinstance(result, Success)
    return result.data


def test_an_open_quest_that_stays_open_gives_an_empty_candidate() -> None:
    check, derive = ScriptedPort(Success(OPEN)), ScriptedPort(Success(NEXT_QUEST))

    candidate = apply(follow(check, derive), state(w.goals()[0]))

    assert candidate == MainQuestCandidate()
    assert derive.calls == []
    request = check.calls[0].request
    assert request.narrations == ("Der Gang stürzt ein.",)
    assert (request.title, request.owners) == ("Finde den Geheimgang", ("Maren",))


@pytest.mark.parametrize(
    "outcome", [MainQuestOutcome.COMPLETED, MainQuestOutcome.FAILED]
)
def test_an_end_with_a_quote_leads_to_the_next_quest(outcome) -> None:
    verdict = MainQuestVerdict(outcome, "Der Gang stürzt ein.")
    check, derive = ScriptedPort(Success(verdict)), ScriptedPort(Success(NEXT_QUEST))

    candidate = apply(follow(check, derive), state(w.goals()[0]))

    assert candidate == MainQuestCandidate(
        MainQuestEnd(sid("g-main"), outcome, "Der Gang stürzt ein."), NEXT_QUEST
    )
    prepared = derive.calls[0].request
    ended = "erledigt" if outcome is MainQuestOutcome.COMPLETED else "gescheitert"
    assert prepared.ended_quests == (f"Finde den Geheimgang ({ended})",)
    assert prepared.initial_prompt == "Maren kommt in ein Wirtshaus."
    assert prepared.narration == "Der Gang stürzt ein."
    assert prepared.player_characters == ("Maren", "Alma", "Jonas")


def test_an_end_without_a_quote_counts_as_open_but_is_carried_along() -> None:
    check = ScriptedPort(Success(MainQuestVerdict(MainQuestOutcome.COMPLETED)))
    derive = ScriptedPort(Success(NEXT_QUEST))

    candidate = apply(follow(check, derive), state(w.goals()[0]))

    assert candidate.end == MainQuestEnd(sid("g-main"), MainQuestOutcome.COMPLETED, None)
    assert candidate.next is None
    assert derive.calls == []


@pytest.mark.parametrize(
    "goals",
    [
        (),
        (replace(w.goals()[0], status=GoalStatus.ABANDONED, ended_at=StorySequence(1)),),
        (w.goals()[2],),
    ],
    ids=["no-goals", "abandoned", "only-side"],
)
def test_without_an_open_main_quest_only_the_next_is_derived(goals) -> None:
    check, derive = ScriptedPort(Success(OPEN)), ScriptedPort(Success(NEXT_QUEST))

    candidate = apply(follow(check, derive), state(*goals))

    assert candidate == MainQuestCandidate(next=NEXT_QUEST)
    assert check.calls == []


def test_a_game_without_an_opening_derives_without_an_initial_prompt() -> None:
    derive = ScriptedPort(Success(NEXT_QUEST))
    game = state()
    game = replace(game, story=replace(game.story, initialization=None))

    candidate = apply(follow(ScriptedPort(Success(OPEN)), derive), game)

    assert candidate.next == NEXT_QUEST
    assert derive.calls[0].request.initial_prompt == ""


def test_each_call_is_repeated_once() -> None:
    check = ScriptedPort(UNAVAILABLE, Success(COMPLETED))
    derive = ScriptedPort(UNAVAILABLE, Success(NEXT_QUEST))

    candidate = apply(follow(check, derive), state(w.goals()[0]))

    assert candidate.end is not None and candidate.next == NEXT_QUEST
    assert (len(check.calls), len(derive.calls)) == (2, 2)


def test_a_check_that_fails_twice_leaves_the_quest_and_derives_nothing() -> None:
    diagnostics = FakeDiagnosticsLog()
    check, derive = ScriptedPort(UNAVAILABLE), ScriptedPort(Success(NEXT_QUEST))

    candidate = apply(follow(check, derive, diagnostics), state(w.goals()[0]))

    assert candidate == MainQuestCandidate()
    assert (len(check.calls), derive.calls) == (2, [])
    assert [event.log_name() for event in diagnostics.recorded][-1] == "main_quest_failed"


def test_a_derivation_that_fails_twice_keeps_the_end() -> None:
    diagnostics = FakeDiagnosticsLog()
    derive = ScriptedPort(UNAVAILABLE)

    candidate = apply(
        follow(ScriptedPort(Success(COMPLETED)), derive, diagnostics),
        state(w.goals()[0]),
    )

    assert candidate.end is not None and candidate.next is None
    assert len(derive.calls) == 2
    failed = diagnostics.recorded[-1]
    assert failed.log_name() == "main_quest_failed"
    assert failed.log_fields()["call"] == "main_quest_next"
