from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from tests.infrastructure.log_capture import CapturedLogs
from story_game.utils.logging.router import LogRouter
from story_game.application import LLMGenerationCall, ModelSelection
from story_game.application.llm import (
    CandidateLifetime,
    GenerationOptions,
    TurnExtractionRequest,
)
from story_game.domain import RelationKind
from story_game.infrastructure.llm.openai_compatible.turn_extraction_wire import (
    build_request,
    parse_response,
)


def _capture() -> CapturedLogs:
    return CapturedLogs()


def _call(*, with_evidence: bool) -> LLMGenerationCall[TurnExtractionRequest]:
    request = TurnExtractionRequest(
        system_prompts=("Extrahiere die Änderungen.",),
        world_state="[world]",
        narration="Maren geht in den Kerker.",
        language="de",
        with_evidence=with_evidence,
    )
    return LLMGenerationCall(
        model_selection=ModelSelection("groq", "local/extraction-model"),
        generation_options=GenerationOptions(temperature=0.1),
        request=request,
    )


def _candidate_json(*, link_kind: str, quantity: int | None) -> str:
    return json.dumps(
        {
            "new_entities": [],
            "entity_updates": [],
            "added_links": [
                {
                    "source_ref": "maren",
                    "target_ref": "kerker",
                    "kind": link_kind,
                    "quantity": quantity,
                    "description": "",
                }
            ],
            "removed_links": [],
            "added_facts": [],
            "removed_facts": [],
            "deactivated_entities": [],
            "scene": [],
        }
    )


def test_a_stray_quantity_on_a_located_in_link_is_dropped_and_logged() -> None:
    capture = _capture()
    call = _call(with_evidence=False)

    candidate = parse_response(
        call, _candidate_json(link_kind="located_in", quantity=1), call_id="call-9", router=capture.router
    )

    assert candidate.added_links[0].kind is RelationKind.LOCATED_IN
    assert candidate.added_links[0].quantity is None
    (dropped,) = [
        e for e in capture.entries if e["event"] == "openai_compatible.link_quantity_dropped"
    ]
    assert dropped["call_id"] == "call-9"


def test_quantity_is_kept_for_a_contains_link() -> None:
    call = _call(with_evidence=False)

    candidate = parse_response(
        call, _candidate_json(link_kind="contains", quantity=3), call_id=None, router=LogRouter.silent()
    )

    assert candidate.added_links[0].kind is RelationKind.CONTAINS
    assert candidate.added_links[0].quantity == 3


@pytest.mark.parametrize("with_evidence", [False, True])
def test_a_new_entity_states_whether_it_exists_right_after_its_name(with_evidence) -> None:
    schema = build_request(_call(with_evidence=with_evidence)).response_format.schema
    name = "_WireNewEntityWithEvidence" if with_evidence else "_WireNewEntity"
    definition = schema["$defs"][name]

    fields = list(definition["properties"])
    assert fields[fields.index("label") + 1] == "same_as"
    assert "same_as" in definition["required"]
    described = definition["properties"]["same_as"]
    assert {"type": "null"} in described["anyOf"]
    assert "register" in described["description"]


@pytest.mark.parametrize(
    ("answered", "expected"), [("e3", "e3"), (None, None), ("", None), ("  ", None)]
)
def test_same_as_reaches_the_candidate_and_an_empty_one_is_none(answered, expected) -> None:
    answer = json.loads(_candidate_json(link_kind="knows", quantity=None))
    answer["added_links"] = []
    answer["new_entities"] = [
        {
            "local_ref": "n1", "kind": "item", "label": "Zinnkrug", "same_as": answered,
            "description": "", "conditions": [], "aliases": [],
        }
    ]

    candidate = parse_response(
        _call(with_evidence=False), json.dumps(answer), call_id=None, router=LogRouter.silent()
    )

    assert candidate.new_entities[0].same_as == expected


def _facts_json(*facts: dict) -> str:
    answer = json.loads(_candidate_json(link_kind="contains", quantity=None))
    answer["added_links"] = []
    answer["added_facts"] = list(facts)
    return json.dumps(answer)


@pytest.mark.parametrize("with_evidence", [False, True])
@pytest.mark.parametrize(
    ("word", "lifetime"),
    [
        ("momentan", CandidateLifetime.MOMENTARY),
        ("szene", CandidateLifetime.SCENE),
        ("dauerhaft", CandidateLifetime.PERMANENT),
    ],
)
def test_the_lifetime_word_becomes_the_application_value(with_evidence, word, lifetime) -> None:
    fact = {"statement": "s", "subject_ref": None, "lifetime": word}
    if with_evidence:
        fact["evidence"] = "e"

    candidate = parse_response(
        _call(with_evidence=with_evidence),
        _facts_json(fact),
        call_id=None,
        router=LogRouter.silent(),
    )

    assert candidate.added_facts[0].lifetime is lifetime


def test_the_schema_requires_one_of_the_three_lifetime_words() -> None:
    schema = build_request(_call(with_evidence=False)).response_format.schema
    fact = schema["$defs"]["_WireFact"]

    assert "lifetime" in fact["required"]
    assert fact["properties"]["lifetime"]["enum"] == ["momentan", "szene", "dauerhaft"]
    with pytest.raises(ValidationError):
        parse_response(
            _call(with_evidence=False),
            _facts_json({"statement": "s", "subject_ref": None}),
            call_id=None,
            router=LogRouter.silent(),
        )


def test_a_condition_states_how_long_it_lasts_and_an_update_has_no_description() -> None:
    schema = build_request(_call(with_evidence=False)).response_format.schema
    condition = schema["$defs"]["_WireCondition"]
    assert condition["properties"]["lifetime"]["enum"] == ["momentan", "anhaltend"]
    assert "lifetime" in condition["required"]
    update = schema["$defs"]["_WireEntityUpdate"]
    assert set(update["properties"]) == {"handle", "added_conditions", "ended_conditions", "aliases"}
    assert set(update["required"]) == set(update["properties"])
