from __future__ import annotations

import json

from tests.infrastructure.log_capture import CapturedLogs
from story_game.utils.logging.router import LogRouter
from story_game.application import LLMGenerationCall, ModelSelection
from story_game.application.llm import (
    CandidateLifetime,
    CandidateProfile,
    GenerationOptions,
    InitialWorldExtractionRequest,
)
from story_game.domain import PROFILE_FIELDS, RelationKind
from story_game.infrastructure.llm.openai_compatible.initial_extraction_wire import (
    build_request,
    parse_response,
)


def _call() -> LLMGenerationCall[InitialWorldExtractionRequest]:
    return LLMGenerationCall(
        model_selection=ModelSelection("groq", "local/extraction-model"),
        generation_options=GenerationOptions(temperature=0.1),
        request=InitialWorldExtractionRequest(
            system_prompts=("Extrahiere die Welt.",),
            opening_narration="Maren steht im Kerker.",
            language="de",
            perspective="third_person",
            control_mode="director",
        ),
    )


def _capture() -> CapturedLogs:
    return CapturedLogs()


def _candidate_json(*, link_kind: str, quantity: int | None) -> str:
    return json.dumps(
        {
            "entities": [
                {
                    "local_ref": "maren",
                    "kind": "character",
                    "label": "Maren",
                    "description": "",
                    "conditions": [],
                    "aliases": [],
                },
                {
                    "local_ref": "kerker",
                    "kind": "location",
                    "label": "Kerker",
                    "description": "",
                    "conditions": [],
                    "aliases": [],
                },
            ],
            "links": [
                {
                    "source_ref": "maren",
                    "target_ref": "kerker",
                    "kind": link_kind,
                    "quantity": quantity,
                    "description": "",
                }
            ],
            "facts": [],
            "scene_refs": ["kerker"],
            "suggested_title": "Der Kerker",
        }
    )


def test_a_stray_quantity_on_a_located_in_link_is_dropped_and_logged() -> None:
    capture = _capture()

    candidate = parse_response(
        _candidate_json(link_kind="located_in", quantity=1), call_id="call-9", router=capture.router
    )

    assert candidate.links[0].kind is RelationKind.LOCATED_IN
    assert candidate.links[0].quantity is None
    (dropped,) = [
        e for e in capture.entries if e["event"] == "openai_compatible.link_quantity_dropped"
    ]
    assert dropped["call_id"] == "call-9"


def test_quantity_is_kept_for_a_possesses_link() -> None:
    candidate = parse_response(
        _candidate_json(link_kind="possesses", quantity=2), call_id=None, router=LogRouter.silent()
    )

    assert candidate.links[0].kind is RelationKind.POSSESSES
    assert candidate.links[0].quantity == 2


def test_a_condition_at_game_start_has_a_lifetime_and_no_text_of_its_own() -> None:
    schema = build_request(_call()).response_format.schema
    condition = schema["$defs"]["WireCondition"]

    assert set(condition["properties"]) == {"name", "lifetime"}
    assert condition["properties"]["lifetime"]["enum"] == ["momentan", "anhaltend"]


def test_the_condition_words_become_the_application_values() -> None:
    answer = json.loads(_candidate_json(link_kind="located_in", quantity=None))
    answer["entities"][0]["conditions"] = [
        {"name": "blind", "lifetime": "anhaltend"},
        {"name": "lächelt", "lifetime": "momentan"},
    ]

    candidate = parse_response(json.dumps(answer), call_id=None, router=LogRouter.silent())

    assert [c.lifetime for c in candidate.entities[0].conditions] == [
        CandidateLifetime.PERMANENT,
        CandidateLifetime.MOMENTARY,
    ]


def test_a_profile_is_optional_and_says_nothing_where_the_model_says_null() -> None:
    answer = json.loads(_candidate_json(link_kind="located_in", quantity=None))
    answer["entities"][0]["profile"] = {
        "age": " Mitte 30 ",
        "gender": None,
        "appearance": "",
        "background": None,
        "traits": "stur",
        "abilities": None,
    }
    answer["entities"][1]["profile"] = None

    candidate = parse_response(json.dumps(answer), call_id=None, router=LogRouter.silent())

    assert candidate.entities[0].profile == CandidateProfile(age="Mitte 30", traits="stur")
    assert candidate.entities[1].profile is None


def test_the_schema_names_every_profile_field_and_requires_an_answer() -> None:
    schema = build_request(_call()).response_format.schema

    assert list(schema["$defs"]["WireProfile"]["properties"]) == list(PROFILE_FIELDS)
    assert schema["$defs"]["WireProfile"]["required"] == list(PROFILE_FIELDS)
    assert "profile" in schema["$defs"]["_WireEntity"]["required"]
