from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from story_game.application import LLMGenerationCall, ModelSelection
from story_game.application.llm import GenerationOptions, StoryGenerationData, StoryGenerationRequest
from story_game.infrastructure.llm.openai_compatible.models import ChatResponse
from story_game.infrastructure.llm.openai_compatible.story_generation_wire import (
    build_request,
    parse_response,
)


def _call(
    user_prompt: str | None = "Alma klopft.", continuation: str | None = None
) -> LLMGenerationCall[StoryGenerationRequest]:
    request = StoryGenerationRequest(
        system_prompts=("Erzähle weiter.",),
        configuration="Sprache: Deutsch",
        world_state="Alma steht vor einer Tür.",
        story_state="Noch kein Zug.",
        user_prompt=user_prompt,
        continuation_instruction=continuation,
    )
    return LLMGenerationCall(
        model_selection=ModelSelection("lmstudio", "local/story-model"),
        generation_options=GenerationOptions(temperature=0.2, max_output_tokens=32),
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
                "narration": "Die Tür antwortet.",
                "continuation_options": ["Anklopfen", "Weitergehen"],
            }
        ),
        "stop",
    )

    data = parse_response(response)

    assert data == StoryGenerationData(
        "Die Tür antwortet.", ("Anklopfen", "Weitergehen")
    )


def test_parse_response_rejects_unknown_fields() -> None:
    response = ChatResponse(
        json.dumps(
            {
                "narration": "Die Tür antwortet.",
                "continuation_options": ["Anklopfen"],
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

    assert parse_response(response) == StoryGenerationData("Das Ende.", ())


def test_without_input_the_instruction_is_the_last_part_instead_of_the_prompt() -> None:
    content = build_request(_call(None, "Erzähle von selbst weiter.")).messages[1].content

    assert content.endswith("[continue]\nErzähle von selbst weiter.")
    assert "[user_prompt]" not in content


def test_with_input_there_is_no_continue_part() -> None:
    content = build_request(_call()).messages[1].content

    assert content.endswith("[user_prompt]\nAlma klopft.")
    assert "[continue]" not in content


@pytest.mark.parametrize(
    "user_prompt,continuation",
    [(None, None), ("Alma klopft.", "Weiter."), ("   ", None), (None, "  ")],
)
def test_the_request_carries_exactly_one_of_input_and_instruction(
    user_prompt: str | None, continuation: str | None
) -> None:
    with pytest.raises(ValueError):
        _call(user_prompt, continuation)
