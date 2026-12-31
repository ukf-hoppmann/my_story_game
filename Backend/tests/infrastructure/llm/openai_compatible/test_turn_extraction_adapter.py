from __future__ import annotations

import json
from dataclasses import replace

import pytest

from story_game.application import Failure, LLMGenerationCall, ModelSelection, Success
from story_game.application.llm import (
    ExtractionPart,
    GenerationOptions,
    LLMErrorKind,
    TurnExtractionRequest,
)
from story_game.domain import EntityKind, RelationKind

from .adapter_support import Provider, RecordingClient, turn_extraction_adapter



def extraction_request() -> TurnExtractionRequest:
    return TurnExtractionRequest(
        system_prompts=("Vergleiche die Erzählung mit dem Weltausschnitt.",),
        narration="Maren verlässt das Wirtshaus und betritt den Wald.",
        world_state="[entities]\ne1 Maren (character)\ne2 Wirtshaus (location)",
        language="de",
    )


def call(provider: Provider, request: TurnExtractionRequest):
    return LLMGenerationCall(
        model_selection=ModelSelection(provider.provider_id, "local/extraction-model"),
        generation_options=GenerationOptions(temperature=0.1),
        request=request,
    )


def empty_payload(**overrides) -> str:
    payload = {
        "new_entities": [],
        "entity_updates": [],
        "added_links": [],
        "removed_links": [],
        "added_facts": [],
        "removed_facts": [],
        "deactivated_entities": [],
        "scene": [],
    }
    payload.update(overrides)
    return json.dumps(payload)


def test_adapter_requests_strict_json_and_returns_a_typed_candidate(provider: Provider) -> None:
    client = RecordingClient(
        empty_payload(
            new_entities=[
                {
                    "local_ref": "wald",
                    "kind": "location",
                    "label": "Schwarzwald",
                    "same_as": None, "item_type": None,
                    "description": "Dichter Nadelwald.",
                    "conditions": [],
                    "aliases": [],
                    "evidence": "Sie tritt in den Schwarzwald.",
                }
            ],
            entity_updates=[
                {
                    "handle": "e1",
                    "new_conditions": [{"name": "erschöpft", "lifetime": "anhaltend"}],
                    "ended_conditions": [],
                    "aliases": None,
                    "evidence": "Maren ist durchnässt.",
                }
            ],
            added_links=[
                {
                    "source_ref": "e1",
                    "target_ref": "wald",
                    "kind": "located_in",
                    "quantity": None,
                    "description": "",
                    "evidence": "Sie betritt den Wald.",
                }
            ],
            removed_links=[{"handle": "l1", "evidence": "Sie verlässt das Wirtshaus."}],
            added_facts=[{"statement": "Es regnet.", "subject_ref": None, "lifetime": "dauerhaft", "evidence": "in den Regen"}],
            removed_facts=[{"handle": "f2", "evidence": "Das Feuer ist erloschen."}],
            scene=[{"reference": "wald", "evidence": "tritt in den Wald"}],
        )
    )

    result = turn_extraction_adapter(provider, client).extract(call(provider, extraction_request()))

    assert isinstance(result, Success)
    candidate = result.data
    assert candidate.new_entities[0].local_ref == "wald"
    assert candidate.new_entities[0].kind is EntityKind.LOCATION
    assert candidate.entity_updates[0].handle == "e1"
    assert candidate.entity_updates[0].new_conditions[0].name == "erschöpft"
    assert candidate.added_links[0].kind is RelationKind.LOCATED_IN
    assert candidate.removed_links[0].handle == "l1"
    assert candidate.added_facts[0].statement == "Es regnet."
    assert candidate.removed_facts[0].handle == "f2"
    assert candidate.scene[0].reference == "wald"


def test_the_request_carries_narration_and_comparison_excerpt_only(provider: Provider) -> None:
    client = RecordingClient(empty_payload())

    turn_extraction_adapter(provider, client).extract(call(provider, extraction_request()))

    user_message = client.request.messages[1].content
    assert "[narration]" in user_message
    assert "[world_state]" in user_message
    assert "e1 Maren" in user_message
    assert "user_prompt" not in user_message
    assert "genre" not in user_message


def test_the_schema_is_strict_and_free_of_canonical_concepts(provider: Provider) -> None:
    client = RecordingClient(empty_payload())

    turn_extraction_adapter(provider, client).extract(call(provider, extraction_request()))

    response_format = client.request.response_format
    assert response_format is not None
    assert response_format.name == "turn_changes"
    assert response_format.strict is True
    schema_text = json.dumps(response_format.schema)
    for forbidden in ("visibility", "knowledge", "rules", "goals", "uuid"):
        assert forbidden not in schema_text


def test_the_schema_asks_for_a_justification_when_requested(provider: Provider) -> None:
    client = RecordingClient(empty_payload())

    turn_extraction_adapter(provider, client).extract(call(provider, extraction_request()))

    assert "evidence" in json.dumps(client.request.response_format.schema)


def test_the_schema_leaves_justifications_out_when_switched_off(provider: Provider) -> None:
    """Justifications cost output tokens — the slowest resource locally."""
    client = RecordingClient(empty_payload())

    turn_extraction_adapter(provider, client).extract(
        call(provider, replace(extraction_request(), with_evidence=False))
    )

    assert "evidence" not in json.dumps(client.request.response_format.schema)


def test_a_payload_without_justifications_is_accepted_when_switched_off(provider: Provider) -> None:
    client = RecordingClient(empty_payload(removed_links=[{"handle": "l1"}]))

    result = turn_extraction_adapter(provider, client).extract(
        call(provider, replace(extraction_request(), with_evidence=False))
    )

    assert isinstance(result, Success)
    assert result.data.removed_links[0].handle == "l1"
    assert result.data.removed_links[0].evidence is None


def test_a_wrong_provider_is_refused_before_any_call(provider: Provider) -> None:
    client = RecordingClient(empty_payload())

    result = turn_extraction_adapter(provider, client).extract(
        LLMGenerationCall(
            model_selection=ModelSelection("openai", "gpt"),
            generation_options=GenerationOptions(),
            request=extraction_request(),
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is LLMErrorKind.CONFIGURATION
    assert client.request is None


@pytest.mark.parametrize(
    "response_text",
    [
        "not-json",
        "{}",
        '{"new_entities": [], "entity_updates": [], "added_links": [], "removed_links": [], "added_facts": [], "removed_facts": [], "deactivated_entities": [], "scene": [], "evidence": []}',
        '{"new_entities": [{"local_ref": "x", "kind": "unknown", "label": "X", "same_as": null, "item_type": null, "description": "", "conditions": [], "aliases": []}], "entity_updates": [], "added_links": [], "removed_links": [], "added_facts": [], "removed_facts": [], "deactivated_entities": [], "scene": []}',
        '{"new_entities": [], "entity_updates": [], "added_links": [], "removed_links": [{"handle": ""}], "added_facts": [], "removed_facts": [], "deactivated_entities": [], "scene": []}',
    ],
)
def test_adapter_rejects_malformed_or_nonconforming_json(provider: Provider, response_text: str) -> None:
    result = turn_extraction_adapter(provider, RecordingClient(response_text)).extract(
        call(provider, extraction_request())
    )

    assert isinstance(result, Failure)
    assert result.error.kind is LLMErrorKind.INVALID_RESPONSE


def test_knowers_and_learned_facts_become_one_entry_per_figure_and_fact(
    provider: Provider,
) -> None:
    client = RecordingClient(
        empty_payload(
            added_facts=[
                {"statement": "Es regnet.", "subject_ref": None, "lifetime": "dauerhaft", "evidence": "Regen"},
                {
                    "statement": "Maren ist die Erbin.", "subject_ref": "e1", "lifetime": "dauerhaft",
                    "known_by": ["e1", "Jonas", " "], "secret": True, "evidence": "Erbin",
                },
            ],
            learned_facts=[{"handle": "f1", "learned_by": ["e1", "n1"], "evidence": "erfährt"}],
            forgotten_facts=[{"handle": "f2", "forgotten_by": ["e1", " "], "evidence": "vergisst"}],
        )
    )

    result = turn_extraction_adapter(provider, client).extract(call(provider, extraction_request()))

    assert isinstance(result, Success)
    candidate = result.data
    assert [fact.secret for fact in candidate.added_facts] == [False, True]
    assert [
        (k.knower_ref, k.added_fact, k.fact_handle, k.evidence) for k in candidate.knowledge
    ] == [
        ("e1", 1, None, "Erbin"),
        ("Jonas", 1, None, "Erbin"),
        ("e1", None, "f1", "erfährt"),
        ("n1", None, "f1", "erfährt"),
    ]
    assert [
        (k.knower_ref, k.added_fact, k.fact_handle, k.evidence)
        for k in candidate.forgotten_knowledge
    ] == [("e1", None, "f2", "vergisst")]


@pytest.mark.parametrize("with_evidence", [True, False])
def test_the_schema_asks_who_knows_a_fact_and_whether_it_is_secret(
    provider: Provider, with_evidence: bool
) -> None:
    client = RecordingClient(empty_payload())
    request = replace(extraction_request(), with_evidence=with_evidence)

    turn_extraction_adapter(provider, client).extract(call(provider, request))

    schema = client.request.response_format.schema
    fact = next(d for name, d in schema["$defs"].items() if name.startswith("_WireFact"))
    assert {"known_by", "secret"} <= set(fact["required"])
    assert {"learned_facts", "forgotten_facts"} <= set(schema["required"])


@pytest.mark.parametrize(
    ("parts", "asked"),
    [((ExtractionPart.FACTS,), True), ((ExtractionPart.ENTITIES,), False)],
)
def test_only_the_facts_part_asks_who_learns_and_forgets(
    provider: Provider, parts, asked: bool
) -> None:
    client = RecordingClient(empty_payload())
    request = replace(extraction_request(), parts=parts)

    turn_extraction_adapter(provider, client).extract(call(provider, request))

    properties = client.request.response_format.schema["properties"]
    assert ("learned_facts" in properties) is asked
    assert ("forgotten_facts" in properties) is asked
