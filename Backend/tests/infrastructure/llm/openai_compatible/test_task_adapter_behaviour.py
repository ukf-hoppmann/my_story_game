"""What all five text task adapters share, checked for every provider."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

import httpx
import pytest

from story_game.application import Failure, LLMGenerationCall, ModelSelection
from story_game.application.llm import (
    GenerationOptions,
    InitialWorldExtractionRequest,
    LLMError,
    LLMErrorKind,
    StoryGenerationRequest,
    StoryInitializationRequest,
    StorySummaryRequest,
    SummarizedTurn,
    TurnExtractionRequest,
)
from story_game.infrastructure.llm.openai_compatible.client import (
    OpenAiCompatibleClient,
    OpenAiCompatibleSettings,
)
from story_game.infrastructure.llm.openai_compatible.errors import (
    TransportError,
    TransportErrorKind,
)
from tests.infrastructure.log_capture import CapturedLogs

from .adapter_support import (
    Provider,
    RecordingClient,
    initial_extraction_adapter,
    story_generation_adapter,
    story_initialization_adapter,
    summary_adapter,
    turn_extraction_adapter,
)


@dataclass(frozen=True)
class Task:
    name: str
    build: Callable
    method: str
    request: object
    call_type: str
    invalid_text: str
    invalid_message: str


TASKS = (
    Task(
        "story_generation",
        story_generation_adapter,
        "generate",
        StoryGenerationRequest(("System.",), "Konfiguration", "Welt", "Bisher", "Ich klopfe."),
        "story_generation",
        '{"narration": "Geheimtext", "continuation_options": 5}',
        "{label} hat keine gültige Story-Prosa geliefert.",
    ),
    Task(
        "story_initialization",
        story_initialization_adapter,
        "generate",
        StoryInitializationRequest(("System.",), "Konfiguration", "Ein Dungeon."),
        "story_initialization",
        '{"narration": "Geheimtext", "continuation_options": 5}',
        "{label} hat keine gültige Eröffnungsprosa geliefert.",
    ),
    Task(
        "initial_extraction",
        initial_extraction_adapter,
        "extract",
        InitialWorldExtractionRequest(("System.",), "Geheimtext.", "de", "first_person", "player"),
        "world_initialization",
        '{"entities": "Geheimtext"}',
        "{label} hat keinen gültigen Initial-WorldState-Candidate geliefert.",
    ),
    Task(
        "turn_extraction",
        turn_extraction_adapter,
        "extract",
        TurnExtractionRequest(("System.",), "Maren geht.", "[entities]", "de"),
        "turn_changes",
        '{"new_entities": "Geheimtext"}',
        "{label} hat keinen gültigen Änderungsvorschlag geliefert.",
    ),
    Task(
        "summary",
        summary_adapter,
        "summarize",
        StorySummaryRequest(("System.",), (SummarizedTurn("Ich klopfe.", "Geheimtext."),), "de"),
        "unstructured",
        "   ",
        "{label} hat keine gültige Zusammenfassung geliefert.",
    ),
)


@pytest.fixture(params=TASKS, ids=lambda task: task.name)
def task(request: pytest.FixtureRequest) -> Task:
    return request.param


def _call(task: Task, provider_id: str) -> LLMGenerationCall:
    return LLMGenerationCall(
        ModelSelection(provider_id, "local/model"), GenerationOptions(), task.request
    )


def _apply(task: Task, adapter, provider_id: str):
    return getattr(adapter, task.method)(_call(task, provider_id))


def test_a_call_for_another_provider_is_refused_before_transport(
    provider: Provider, task: Task
) -> None:
    client = RecordingClient()

    result = _apply(task, task.build(provider, client), "openai")

    assert result == Failure(
        LLMError(
            LLMErrorKind.CONFIGURATION,
            f"Der {provider.adapter_name}-Adapter wurde mit einem anderen Provider aufgerufen.",
        )
    )
    assert client.request is None


@pytest.mark.parametrize("kind", list(TransportErrorKind))
def test_a_transport_failure_becomes_the_same_llm_error_and_is_not_logged_by_the_adapter(
    provider: Provider, task: Task, kind: TransportErrorKind
) -> None:
    logs = CapturedLogs()
    client = RecordingClient(
        error=TransportError(kind, "Meldung des Clients.", retryable=True, timeout_seconds=7.0)
    )

    result = _apply(task, task.build(provider, client, logs.router), provider.provider_id)

    assert result == Failure(
        LLMError(
            LLMErrorKind(kind.value),
            "Meldung des Clients.",
            retryable=True,
            timeout_seconds=7.0,
        )
    )
    assert logs.entries == []


def test_an_invalid_answer_is_reported_and_logged_without_model_text(
    provider: Provider, task: Task
) -> None:
    logs = CapturedLogs()
    client = RecordingClient(task.invalid_text)

    result = _apply(task, task.build(provider, client, logs.router), provider.provider_id)

    assert result == Failure(
        LLMError(LLMErrorKind.INVALID_RESPONSE, task.invalid_message.format(label=provider.label))
    )
    (entry,) = logs.entries
    assert entry["event"] == "llm.response_invalid"
    assert entry["call_id"] == "call-1"
    assert entry["call_type"] == task.call_type
    assert entry["model"] == "local/model"
    assert entry["chars"] == len(task.invalid_text)
    assert "Geheimtext" not in repr(entry)


def test_call_and_response_invalid_of_one_call_share_the_call_id(
    provider: Provider, task: Task
) -> None:
    logs = CapturedLogs()
    content = task.invalid_text if task.call_type != "unstructured" else "   "
    body = {"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}
    http_client = httpx.Client(
        transport=httpx.MockTransport(lambda incoming: httpx.Response(200, content=json.dumps(body)))
    )
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"),
        http_client=http_client,
        router=logs.router,
    )

    result = _apply(task, task.build(provider, client, logs.router), provider.provider_id)

    assert isinstance(result, Failure)
    (call,) = [entry for entry in logs.entries if entry["event"] == "llm.call"]
    invalid = [entry for entry in logs.entries if entry["event"] == "llm.response_invalid"]
    if task.call_type == "unstructured":
        # Eine leere Antwort lehnt schon der Client ab; der Adapter protokolliert nichts.
        assert invalid == []
    else:
        assert call["call_id"] and [entry["call_id"] for entry in invalid] == [call["call_id"]]
    http_client.close()
