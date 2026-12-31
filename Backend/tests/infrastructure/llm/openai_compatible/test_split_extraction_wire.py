"""Schema and parsing of one part of a split extraction (TASK-055)."""

from __future__ import annotations

import json
import threading

import httpx

from story_game.application.llm import (
    CandidateLifetime,
    ExtractionPart,
    GenerationOptions,
    LLMGenerationCall,
    ModelSelection,
    TurnExtractionRequest,
)
from story_game.infrastructure.llm.openai_compatible.client import (
    OpenAiCompatibleClient,
    OpenAiCompatibleSettings,
)
from story_game.infrastructure.llm.openai_compatible.turn_extraction_wire import (
    build_request,
    parse_response,
)
from story_game.utils.logging.router import LogRouter


def call(*parts: ExtractionPart) -> LLMGenerationCall[TurnExtractionRequest]:
    return LLMGenerationCall(
        ModelSelection("lmstudio", "m"),
        GenerationOptions(temperature=0.1),
        TurnExtractionRequest(
            system_prompts=("p",),
            narration="n",
            world_state="w",
            language="de",
            parts=parts,
        ),
    )


def test_a_part_asks_only_for_its_areas() -> None:
    response = build_request(call(ExtractionPart.FACTS)).response_format

    assert set(response.schema["properties"]) == {
        "added_facts", "removed_facts", "learned_facts", "forgotten_facts",
    }
    assert response.name == "turn_changes_facts"
    assert "name of a new entity" in json.dumps(response.schema)
    assert "local_ref" not in json.dumps(response.schema)


def test_the_scene_is_asked_where_new_places_are_created() -> None:
    entities = build_request(call(ExtractionPart.ENTITIES)).response_format.schema
    relations = build_request(call(ExtractionPart.RELATIONS)).response_format.schema

    # The new places come first, so the scene can name their local reference.
    assert list(entities["properties"]) == [
        "new_entities", "entity_updates", "deactivated_entities", "scene",
    ]
    assert set(relations["properties"]) == {"added_links", "removed_links"}


def test_all_parts_keep_the_full_schema_and_name() -> None:
    response = build_request(call(*ExtractionPart)).response_format

    assert response.name == "turn_changes"
    assert len(response.schema["properties"]) == 10


def test_a_part_answer_leaves_the_other_areas_empty() -> None:
    answer = {"added_facts": [{"statement": "s", "subject_ref": None, "lifetime": "szene",
                               "evidence": "e"}],
              "removed_facts": []}

    candidate = parse_response(
        call(ExtractionPart.FACTS), json.dumps(answer), call_id=None, router=LogRouter.silent()
    )

    assert candidate.added_facts[0].statement == "s"
    assert candidate.added_facts[0].lifetime is CandidateLifetime.SCENE
    assert candidate.new_entities == candidate.scene == ()


def test_the_client_serves_parallel_requests() -> None:
    barrier = threading.Barrier(3)

    def handler(request: httpx.Request) -> httpx.Response:
        barrier.wait(timeout=5)
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}
        )

    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://model.invalid/v1"),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    answers: list[str] = []
    request = build_request(call(ExtractionPart.FACTS))
    threads = [
        threading.Thread(target=lambda: answers.append(client.complete(request).text))
        for _ in range(3)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert answers == ["{}"] * 3
