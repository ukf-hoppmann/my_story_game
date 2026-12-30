from __future__ import annotations

from story_game.application import Failure, Success
from story_game.application.diagnostics import ModelCallFailed
from story_game.application.llm import LLMError, LLMErrorKind
from story_game.application.main_quest.derive_main_quest import DeriveMainQuestRequest
from story_game.application.story_turn_errors import StoryTurnErrorKind
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.main_quest_double import NEXT_QUEST, ScriptedPort, derive_operation
from tests.application.test_generate_story import FixedConfigurationResolver


def request(**changes) -> DeriveMainQuestRequest:
    story = w.story("Du betrittst den Raum.")
    values = {
        "configuration": w.configuration(),
        "initial_prompt": "Maren kommt in ein Wirtshaus.",
        "summaries": story.summaries,
        "recent_turns": story.turns,
        "narration": "Der Gang stürzt ein.",
        "player_characters": ("Maren", "Alma"),
        "ended_quests": (w.goals()[1],),
    }
    values.update(changes)
    return DeriveMainQuestRequest(**values)


def test_the_call_is_made_with_the_story_model_and_the_story_as_prompted() -> None:
    port = ScriptedPort(Success(NEXT_QUEST))
    resolver = FixedConfigurationResolver()

    result = derive_operation(port, resolver).apply(request())

    assert result == Success(NEXT_QUEST)
    assert resolver.task.value == "story"
    prepared = port.calls[0].request
    assert prepared.system_prompts[0].startswith("Diese Geschichte braucht eine Hauptquest")
    assert "Eine raue, ressourcenarme" in prepared.configuration
    assert prepared.initial_prompt == "Maren kommt in ein Wirtshaus."
    assert prepared.story_state == (
        "[summary]\nMaren hat das Wirtshaus erreicht.\n\n"
        "[recent_turns]\nZug 1\nSpieler: Eingabe 1\nErzählung: Du betrittst den Raum."
    )
    assert prepared.narration == "Der Gang stürzt ein."
    assert prepared.player_characters == ("Maren", "Alma")
    assert prepared.ended_quests == ("Erreiche das Wirtshaus (erledigt)",)


def test_without_an_earlier_turn_the_story_says_so() -> None:
    port = ScriptedPort(Success(NEXT_QUEST))

    derive_operation(port).apply(
        request(summaries=(), recent_turns=(), ended_quests=(), player_characters=())
    )

    prepared = port.calls[0].request
    assert prepared.story_state == "Es gibt noch keine erzählte Vorgeschichte."
    assert prepared.ended_quests == ()


def test_the_prompt_origin_names_the_derivation_task() -> None:
    diagnostics = FakeDiagnosticsLog()

    derive_operation(diagnostics=diagnostics).apply(request())

    origin = next(f for step, f in diagnostics.traced if step == "prompt_origin")
    assert [item.value for item in origin["prompt_ids"]] == ["main_quest_next"]


def test_a_failed_call_is_recorded() -> None:
    diagnostics = FakeDiagnosticsLog()
    port = ScriptedPort(Failure(LLMError(LLMErrorKind.UNAVAILABLE, "Weg.")))

    result = derive_operation(port, diagnostics=diagnostics).apply(request())

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.MODEL_FAILURE
    (event,) = diagnostics.recorded
    assert isinstance(event, ModelCallFailed)
    assert event.task == "main_quest_next"
