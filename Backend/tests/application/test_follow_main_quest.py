from __future__ import annotations

from dataclasses import replace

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
from story_game.domain import GoalStatus, StorySequence
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.main_quest_double import (
    COMPLETED,
    OPEN,
    ScriptedPort,
    check_operation,
)
from tests.ids import sid

UNAVAILABLE = Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Weg."))


def follow(check, diagnostics=None):
    diagnostics = diagnostics or FakeDiagnosticsLog()
    return FollowMainQuest(
        check_operation(check, diagnostics=diagnostics), diagnostics
    )


def state(*goals):
    game = w.game_state((w.TAVERN,), "Du betrittst den Raum.")
    return replace(game, world=replace(game.world, goals=goals))


def apply(operation, game) -> MainQuestCandidate:
    result = operation.apply(FollowMainQuestRequest(game, "Der Gang stürzt ein."))
    assert isinstance(result, Success)
    return result.data


def test_an_open_quest_that_stays_open_gives_an_empty_candidate() -> None:
    check = ScriptedPort(Success(OPEN))

    candidate = apply(follow(check), state(w.goals()[0]))

    assert candidate == MainQuestCandidate()
    request = check.calls[0].request
    assert request.narrations == ("Der Gang stürzt ein.",)
    assert (request.title, request.owners) == ("Finde den Geheimgang", ("Maren",))


@pytest.mark.parametrize(
    "outcome", [MainQuestOutcome.COMPLETED, MainQuestOutcome.FAILED]
)
def test_an_end_with_a_quote_is_the_candidate(outcome) -> None:
    verdict = MainQuestVerdict(outcome, "Der Gang stürzt ein.")

    candidate = apply(follow(ScriptedPort(Success(verdict))), state(w.goals()[0]))

    assert candidate == MainQuestCandidate(
        MainQuestEnd(sid("g-main"), outcome, "Der Gang stürzt ein.")
    )


def test_an_end_without_a_quote_is_carried_along_for_the_approval() -> None:
    check = ScriptedPort(Success(MainQuestVerdict(MainQuestOutcome.COMPLETED)))

    candidate = apply(follow(check), state(w.goals()[0]))

    assert candidate.end == MainQuestEnd(sid("g-main"), MainQuestOutcome.COMPLETED, None)


@pytest.mark.parametrize(
    "goals",
    [
        (),
        (replace(w.goals()[0], status=GoalStatus.ABANDONED, ended_at=StorySequence(1)),),
        (w.goals()[2],),
    ],
    ids=["no-goals", "abandoned", "only-side"],
)
def test_without_an_open_main_quest_nothing_is_asked(goals) -> None:
    check = ScriptedPort(Success(COMPLETED))

    candidate = apply(follow(check), state(*goals))

    assert candidate == MainQuestCandidate()
    assert check.calls == []


def test_the_call_is_repeated_once() -> None:
    check = ScriptedPort(UNAVAILABLE, Success(COMPLETED))

    candidate = apply(follow(check), state(w.goals()[0]))

    assert candidate.end is not None
    assert len(check.calls) == 2


def test_a_check_that_fails_twice_leaves_the_quest_and_is_logged() -> None:
    diagnostics = FakeDiagnosticsLog()
    check = ScriptedPort(UNAVAILABLE)

    candidate = apply(follow(check, diagnostics), state(w.goals()[0]))

    assert candidate == MainQuestCandidate()
    assert len(check.calls) == 2
    failed = diagnostics.recorded[-1]
    assert failed.log_name() == "main_quest_failed"
    assert failed.log_fields()["call"] == "main_quest_check"
