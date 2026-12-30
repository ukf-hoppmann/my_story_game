from __future__ import annotations

import json
from dataclasses import replace

import pytest
from pydantic import ValidationError

from story_game.application import LLMGenerationCall, ModelSelection
from story_game.application.initialization_models import (
    ControllableCharacterSeed,
)
from story_game.application.llm import (
    GenerationOptions,
    InitialStoryText,
    StoryInitializationRequest,
)
from story_game.domain import CharacterProfile
from story_game.infrastructure.llm.openai_compatible.models import ChatResponse
from story_game.infrastructure.llm.openai_compatible.story_initialization_wire import (
    build_request,
    parse_response,
)


def _call() -> LLMGenerationCall[StoryInitializationRequest]:
    request = StoryInitializationRequest(
        system_prompts=("Erzeuge die Eröffnung.",),
        configuration="Sprache: de",
        initial_prompt="Maren und Alma gehen in den Dungeon.",
    )
    return LLMGenerationCall(
        model_selection=ModelSelection("lmstudio", "local/story-model"),
        generation_options=GenerationOptions(temperature=0.5),
        request=request,
    )


def test_build_request_asks_for_strict_structured_output() -> None:
    request = build_request(_call())

    assert request.response_format is not None
    assert request.response_format.strict is True
    schema = request.response_format.schema
    fields = {"narration", "continuation_options", "suggested_title"}
    assert set(schema["properties"]) == fields
    assert set(schema["required"]) == fields
    assert schema["additionalProperties"] is False


def test_parse_response_maps_narration_and_continuation_options() -> None:
    response = ChatResponse(
        json.dumps(
            {
                "narration": "Maren hebt die Fackel.",
                "continuation_options": ["Weitergehen", "Lauschen"],
            }
        ),
        "stop",
    )

    data = parse_response(response)

    assert data == InitialStoryText(
        "Maren hebt die Fackel.", ("Weitergehen", "Lauschen")
    )


def test_parse_response_rejects_unknown_fields() -> None:
    response = ChatResponse(
        json.dumps(
            {
                "narration": "Maren hebt die Fackel.",
                "continuation_options": ["Weitergehen"],
                "unexpected": "value",
            }
        ),
        "stop",
    )

    with pytest.raises(ValidationError):
        parse_response(response)


def test_parse_response_rejects_non_json_text() -> None:
    response = ChatResponse("kein JSON", "stop")

    with pytest.raises(ValidationError):
        parse_response(response)


def test_parse_response_accepts_an_empty_option_list() -> None:
    response = ChatResponse(
        json.dumps({"narration": "Das Ende.", "continuation_options": []}),
        "stop",
    )

    assert parse_response(response) == InitialStoryText("Das Ende.", ())


def test_the_opening_gets_only_the_filled_profile_fields() -> None:
    call = _call()
    seeds = (
        ControllableCharacterSeed(
            "Brina", "Botin.", CharacterProfile(age="Mitte 30", traits="stur")
        ),
        ControllableCharacterSeed("Odo"),
    )

    request = build_request(
        replace(call, request=replace(call.request, controllable_characters=seeds))
    )

    text = request.messages[1].content
    assert "Steckbrief: Alter: Mitte 30; Charakterzüge: stur" in text
    assert text.count("Steckbrief:") == 1


def _answer(**extra: object) -> ChatResponse:
    return ChatResponse(
        json.dumps({"narration": "Prosa.", "continuation_options": [], **extra}), "stop"
    )


def test_the_opening_never_asks_for_a_main_quest() -> None:
    schema = build_request(_call()).response_format.schema

    assert set(schema["properties"]) == {
        "narration",
        "continuation_options",
        "suggested_title",
    }
    with pytest.raises(ValidationError):
        parse_response(_answer(main_quest=None))


def test_the_opening_reads_the_suggested_title() -> None:
    answer = _answer(suggested_title="  Der alte Dungeon  ")

    data = parse_response(answer)

    assert data.suggested_title == "Der alte Dungeon"


@pytest.mark.parametrize("extra", [{}, {"suggested_title": None}, {"suggested_title": 3}])
def test_a_missing_or_unusable_title_keeps_the_opening(extra: dict) -> None:
    assert parse_response(_answer(**extra)).suggested_title == ""
