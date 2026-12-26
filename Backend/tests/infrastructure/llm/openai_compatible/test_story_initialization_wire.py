from __future__ import annotations

import json
from dataclasses import replace

import pytest
from pydantic import ValidationError

from story_game.application import LLMGenerationCall, ModelSelection
from story_game.application.initialization_models import ControllableCharacterSeed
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
    assert set(schema["properties"]) == {"narration", "continuation_options"}
    assert set(schema["required"]) == {"narration", "continuation_options"}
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
    assert "Steckbrief: Alter: Mitte 30; Eigenschaften: stur" in text
    assert text.count("Steckbrief:") == 1
