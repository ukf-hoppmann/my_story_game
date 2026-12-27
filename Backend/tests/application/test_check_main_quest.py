from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application import Failure, Success
from story_game.application.diagnostics import ModelCallFailed
from story_game.application.llm import (
    LLMError,
    LLMErrorKind,
    MainQuestAchievement,
    MainQuestOutcome,
    MainQuestStageState,
    MainQuestVerdict,
)
from story_game.application.main_quest.check_main_quest import CheckMainQuestRequest
from story_game.application.story_turn_errors import StoryTurnErrorKind
from story_game.domain import GoalStage, GoalStageEntry, StorySequence
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.main_quest_double import COMPLETED, ScriptedPort, check_operation
from tests.application.test_generate_story import FixedConfigurationResolver


def request(*narrations: str) -> CheckMainQuestRequest:
    return CheckMainQuestRequest(
        narrations or ("Du stehst im Geheimgang.",),
        "Finde den Geheimgang",
        "Maren sucht den Geheimgang.",
        (GoalStage("Geheimgang finden", 2, (GoalStageEntry("Karte", StorySequence(1)),)),),
        ("Maren",),
        w.configuration(),
    )


def _fields(diagnostics, step):
    return next(fields for name, fields in diagnostics.traced if name == step)


def test_the_call_carries_the_task_the_quest_and_every_narration() -> None:
    port = ScriptedPort(Success(COMPLETED))
    resolver = FixedConfigurationResolver()

    result = check_operation(port, resolver).apply(request("Eins.", "Zwei."))

    assert result == Success(COMPLETED)
    assert resolver.task.value == "extraction"
    (call,) = port.calls
    assert call.request.narrations == ("Eins.", "Zwei.")
    assert call.request.title == "Finde den Geheimgang"
    assert call.request.description == "Maren sucht den Geheimgang."
    assert call.request.owners == ("Maren",)
    assert call.request.stages == (
        MainQuestStageState("Geheimgang finden", 2, ("Karte",)),
    )
    assert call.request.language == "de"
    assert call.request.system_prompts[0].startswith(
        "Du prüfst, was die Erzählung in [narration]"
    )


@pytest.mark.parametrize(
    ("quote", "verbatim"),
    [("Du stehst im Geheimgang.", True), ("Maren ist am Ziel.", False)],
)
def test_it_is_only_logged_whether_the_quote_is_in_the_narration(
    quote: str, verbatim: bool
) -> None:
    diagnostics = FakeDiagnosticsLog()
    verdict = MainQuestVerdict(MainQuestOutcome.FAILED, quote)

    result = check_operation(
        ScriptedPort(Success(verdict)), diagnostics=diagnostics
    ).apply(request())

    assert result == Success(verdict)
    assert _fields(diagnostics, "check_main_quest.result")["quote_in_narration"] is verbatim


def test_an_open_verdict_has_no_quote() -> None:
    assert MainQuestVerdict(MainQuestOutcome.OPEN, "Ein Plan.").quote is None
    assert MainQuestVerdict(MainQuestOutcome.FAILED, "  ").quote is None


def test_the_prompt_origin_names_the_check_task() -> None:
    diagnostics = FakeDiagnosticsLog()

    check_operation(diagnostics=diagnostics).apply(request())

    origin = _fields(diagnostics, "prompt_origin")
    assert [item.value for item in origin["prompt_ids"]] == ["main_quest_check"]


def test_a_failed_call_is_recorded_and_not_retried() -> None:
    diagnostics = FakeDiagnosticsLog()
    error = LLMError(LLMErrorKind.INVALID_RESPONSE, "Unbrauchbar.")
    port = ScriptedPort(Failure(error))

    result = check_operation(port, diagnostics=diagnostics).apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.INVALID_MODEL_RESPONSE
    assert len(port.calls) == 1
    (event,) = diagnostics.recorded
    assert isinstance(event, ModelCallFailed)
    assert event.task == "main_quest_check"


def test_an_unknown_prompt_package_fails_before_the_call() -> None:
    port = ScriptedPort(Success(COMPLETED))
    broken = replace(w.configuration(), prompt_package_id="does.not.exist")

    result = check_operation(port).apply(replace(request(), configuration=broken))

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.INVALID_CONFIGURATION
    assert port.calls == []


def test_a_verdict_cannot_complete_a_quest() -> None:
    with pytest.raises(ValueError):
        MainQuestVerdict(MainQuestOutcome.COMPLETED, "Ja.")


def test_how_many_of_the_named_quotes_are_in_the_narration_is_logged() -> None:
    diagnostics = FakeDiagnosticsLog()
    verdict = MainQuestVerdict(
        MainQuestOutcome.OPEN,
        achieved=(
            MainQuestAchievement("Du stehst im Geheimgang.", "s1", "Gang"),
            MainQuestAchievement("Erfunden.", "s1", "Karte"),
        ),
    )

    check_operation(
        ScriptedPort(Success(verdict)), diagnostics=diagnostics
    ).apply(request())

    fields = _fields(diagnostics, "check_main_quest.result")
    assert (fields["achieved_count"], fields["achieved_in_narration"]) == (2, 1)
