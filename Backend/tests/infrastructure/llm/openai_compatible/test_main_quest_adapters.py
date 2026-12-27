from __future__ import annotations

import pytest

from story_game.application import Failure, LLMGenerationCall, ModelSelection, Success
from story_game.application.initialization_models import ProposedMainQuest, ProposedStage
from story_game.application.llm import (
    GenerationOptions,
    LLMErrorKind,
    MainQuestCheckRequest,
    MainQuestDerivationRequest,
    MainQuestOutcome,
    MainQuestVerdict,
)

from .adapter_support import (
    Provider,
    RecordingClient,
    main_quest_check_adapter,
    main_quest_derivation_adapter,
)


def _call(provider: Provider, request):
    return LLMGenerationCall(
        ModelSelection(provider.provider_id, "local/model"),
        GenerationOptions(temperature=0.2, max_output_tokens=300),
        request,
    )


CHECK = MainQuestCheckRequest(
    ("Prüfe.",), ("Eins.", "Zwei."), "Jonas finden", "Er ist gefunden.", ("Mira", "Tom"), "de"
)
DERIVATION = MainQuestDerivationRequest(
    ("Leite ab.",),
    "Sprache: de",
    "Mira sucht Jonas.",
    "[summary]\nWas war.",
    "Jonas ist da.",
    ("Mira",),
    ("Jonas finden (erledigt)",),
)


def test_the_check_sends_quest_and_narration_and_reads_the_verdict(
    provider: Provider,
) -> None:
    client = RecordingClient('{"outcome": "completed", "quote": "Zwei."}')

    result = main_quest_check_adapter(provider, client).check(_call(provider, CHECK))

    assert result == Success(MainQuestVerdict(MainQuestOutcome.COMPLETED, "Zwei."))
    request = client.request
    assert (request.temperature, request.max_tokens) == (0.2, 300)
    assert request.response_format.name == "main_quest_check"
    assert request.response_format.schema["properties"]["outcome"]["enum"] == [
        "open",
        "completed",
        "failed",
    ]
    assert request.messages[0].content == "Prüfe."
    assert request.messages[1].content == (
        "[language]\nde\n\n"
        "[main_quest]\ntitle: Jonas finden\ndescription: Er ist gefunden.\n"
        "owners: Mira, Tom\n\n"
        "[narration]\nEins.\n\nZwei."
    )


@pytest.mark.parametrize(
    "answer",
    ['{"outcome": "abandoned", "quote": ""}', '{"outcome": "open"', "{}"],
)
def test_an_unusable_verdict_is_an_invalid_response(
    provider: Provider, answer: str
) -> None:
    result = main_quest_check_adapter(provider, RecordingClient(answer)).check(
        _call(provider, CHECK)
    )

    assert isinstance(result, Failure)
    assert result.error.kind is LLMErrorKind.INVALID_RESPONSE


def test_the_derivation_sends_the_story_and_reads_the_quest(provider: Provider) -> None:
    client = RecordingClient('{"title": " Jonas heimbringen ", "description": "Er ist zu Hause."}')

    result = main_quest_derivation_adapter(provider, client).derive(
        _call(provider, DERIVATION)
    )

    assert result == Success(ProposedMainQuest("Jonas heimbringen", "Er ist zu Hause."))
    assert client.request.response_format.name == "main_quest_next"
    assert client.request.messages[1].content == (
        "[configuration]\nSprache: de\n\n"
        "[initial_prompt]\nMira sucht Jonas.\n\n"
        "[summary]\nWas war.\n\n"
        "[narration]\nJonas ist da.\n\n"
        "[player_characters]\nMira\n\n"
        "[ended_quests]\nJonas finden (erledigt)"
    )


@pytest.mark.parametrize(
    "answer",
    ['{"title": " ", "description": "x"}', '{"title": "x", "description": ""}', "{}"],
)
def test_an_empty_quest_is_an_invalid_response(provider: Provider, answer: str) -> None:
    result = main_quest_derivation_adapter(provider, RecordingClient(answer)).derive(
        _call(provider, DERIVATION)
    )

    assert isinstance(result, Failure)
    assert result.error.kind is LLMErrorKind.INVALID_RESPONSE


def test_the_derivation_reads_the_stages(provider: Provider) -> None:
    answer = (
        '{"title": "Vertrauen", "description": "x",'
        ' "stages": [{"text": "Auftraege", "target": 9}, {"text": " ", "target": 1}]}'
    )

    result = main_quest_derivation_adapter(provider, RecordingClient(answer)).derive(
        _call(provider, DERIVATION)
    )

    assert result == Success(
        ProposedMainQuest("Vertrauen", "x", (ProposedStage("Auftraege", 5),))
    )
