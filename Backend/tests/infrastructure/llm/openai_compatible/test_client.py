from __future__ import annotations

import json
import logging

import httpx
import pytest

from tests.infrastructure.log_capture import CapturedLogs
from story_game.infrastructure.llm.openai_compatible.client import (
    OpenAiCompatibleClient,
    OpenAiCompatibleSettings,
)
from story_game.infrastructure.llm.openai_compatible.errors import (
    TransportError,
    TransportErrorKind,
)
from story_game.infrastructure.llm.openai_compatible.models import (
    ChatMessage,
    ChatRequest,
    JsonSchema,
)


def request() -> ChatRequest:
    return ChatRequest(
        model="local/story-model",
        messages=(ChatMessage("user", "Hallo"),),
        temperature=0.0,
        max_tokens=16,
        response_format=JsonSchema(
            name="answer",
            strict=True,
            schema={
                "type": "object",
                "properties": {"answer": {"type": "string"}},
                "required": ["answer"],
                "additionalProperties": False,
            },
        ),
    )


def test_client_posts_openai_compatible_payload_and_parses_response() -> None:
    observed: dict[str, object] = {}

    def handler(incoming: httpx.Request) -> httpx.Response:
        observed["url"] = str(incoming.url)
        observed["authorization"] = incoming.headers.get("authorization")
        observed["payload"] = json.loads(incoming.content)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": "Antwort"}, "finish_reason": "stop"}
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    http_client = httpx.Client(transport=transport, base_url="http://provider.test/v1/")
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1", api_token="secret"),
        http_client=http_client,
    )

    response = client.complete(request())

    assert response.text == "Antwort"
    assert observed["url"] == "http://provider.test/v1/chat/completions"
    assert observed["authorization"] == "Bearer secret"
    assert observed["payload"]["model"] == "local/story-model"  # type: ignore[index]
    assert observed["payload"]["response_format"] == {  # type: ignore[index]
        "type": "json_schema",
        "json_schema": {
            "name": "answer",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {"answer": {"type": "string"}},
                "required": ["answer"],
                "additionalProperties": False,
            },
        },
    }
    http_client.close()


def test_client_omits_authorization_header_without_a_token() -> None:
    observed: dict[str, object] = {}

    def handler(incoming: httpx.Request) -> httpx.Response:
        observed["authorization"] = incoming.headers.get("authorization")
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "Antwort"}, "finish_reason": "stop"}]},
        )

    http_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://provider.test/v1/")
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"), http_client=http_client
    )

    client.complete(request())

    assert observed["authorization"] is None
    http_client.close()


def _capture() -> CapturedLogs:
    return CapturedLogs()


def _handler(incoming: httpx.Request) -> httpx.Response:
    del incoming
    return httpx.Response(
        200,
        json={"choices": [{"message": {"role": "assistant", "content": "Antwort"}, "finish_reason": "stop"}]},
    )


def test_raw_request_and_response_go_to_the_content_channel_only() -> None:
    capture = _capture()
    http_client = httpx.Client(
        transport=httpx.MockTransport(_handler), base_url="http://provider.test/v1/"
    )
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"),
        http_client=http_client,
        router=capture.router,
    )

    client.complete(request())

    contents = {e["event"]: e for e in capture.content.entries}
    assert contents["openai_compatible.request"]["payload"]["model"] == "local/story-model"
    assert contents["openai_compatible.raw_response"]["body"]
    # Analysis only references the content entries and carries no text.
    refs = {e["content"] for e in capture.analysis.entries if "content" in e}
    assert refs == {e["content_id"] for e in capture.content.entries}
    assert "Hallo" not in repr(capture.analysis.entries)
    assert "Antwort" not in repr(capture.analysis.entries)
    assert "Hallo" not in repr(capture.entries)
    http_client.close()


def test_the_operational_channel_never_carries_the_request_or_response() -> None:
    capture = _capture()
    http_client = httpx.Client(
        transport=httpx.MockTransport(_handler), base_url="http://provider.test/v1/"
    )
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"), http_client=http_client,
        router=capture.router,
    )

    client.complete(request())

    # Only the per-call summary line; never the prompt or the response text.
    assert [entry["event"] for entry in capture.entries] == ["llm.call"]
    assert "Hallo" not in repr(capture.entries)
    assert "Antwort" not in repr(capture.entries)
    http_client.close()


def test_constructing_the_client_never_resolves_settings_up_front() -> None:
    """A provider settings factory that requires a not-yet-configured token

    (Groq, Gemini) must not fail Composition Root startup merely because the
    client was constructed — only when it is actually called.
    """

    def resolve_settings() -> OpenAiCompatibleSettings:
        raise ValueError("kein Key konfiguriert")

    client = OpenAiCompatibleClient(resolve_settings)
    client.close()


def test_complete_translates_a_settings_value_error_into_a_typed_authentication_error() -> None:
    def resolve_settings() -> OpenAiCompatibleSettings:
        raise ValueError("kein Key konfiguriert")

    client = OpenAiCompatibleClient(resolve_settings)

    with pytest.raises(TransportError) as failure:
        client.complete(request())

    assert failure.value.kind == TransportErrorKind.AUTHENTICATION
    client.close()


def test_client_reresolves_settings_on_every_call() -> None:
    calls: list[str | None] = []

    def handler(incoming: httpx.Request) -> httpx.Response:
        calls.append(incoming.headers.get("authorization"))
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "Antwort"}, "finish_reason": "stop"}]},
        )

    tokens = iter(["first", "second"])
    http_client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://provider.test/v1/")
    client = OpenAiCompatibleClient(
        lambda: OpenAiCompatibleSettings("http://provider.test/v1", api_token=next(tokens)),
        http_client=http_client,
    )

    client.complete(request())
    client.complete(request())

    assert calls == ["Bearer first", "Bearer second"]
    http_client.close()


@pytest.mark.parametrize(
    ("status_code", "kind"),
    [
        (401, TransportErrorKind.AUTHENTICATION),
        (404, TransportErrorKind.MODEL_UNAVAILABLE),
        (413, TransportErrorKind.CONTEXT_LIMIT),
        (429, TransportErrorKind.RATE_LIMITED),
        (500, TransportErrorKind.UNAVAILABLE),
    ],
)
def test_client_maps_relevant_http_statuses(status_code: int, kind: TransportErrorKind) -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(status_code, text="provider detail"))
    http_client = httpx.Client(transport=transport, base_url="http://provider.test/v1/")
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"), http_client=http_client
    )

    with pytest.raises(TransportError) as failure:
        client.complete(request())

    assert failure.value.kind == kind
    http_client.close()


def test_client_rejects_invalid_wire_response() -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"choices": []}))
    http_client = httpx.Client(transport=transport, base_url="http://provider.test/v1/")
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"), http_client=http_client
    )

    with pytest.raises(TransportError) as failure:
        client.complete(request())

    assert failure.value.kind == TransportErrorKind.INVALID_RESPONSE
    http_client.close()


def test_transport_timeout_carries_the_configured_limit() -> None:
    def handler(incoming: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=incoming)

    http_client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="http://provider.test/v1/"
    )
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1", timeout_seconds=42.5),
        http_client=http_client,
    )

    with pytest.raises(TransportError) as raised:
        client.complete(request())

    assert raised.value.kind is TransportErrorKind.TIMEOUT
    assert raised.value.timeout_seconds == 42.5
    http_client.close()


def test_gateway_timeout_status_carries_the_configured_limit() -> None:
    http_client = httpx.Client(
        transport=httpx.MockTransport(lambda incoming: httpx.Response(504)),
        base_url="http://provider.test/v1/",
    )
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1", timeout_seconds=30.0),
        http_client=http_client,
    )

    with pytest.raises(TransportError) as raised:
        client.complete(request())

    assert raised.value.timeout_seconds == 30.0
    http_client.close()


def test_other_transport_errors_carry_no_limit() -> None:
    http_client = httpx.Client(
        transport=httpx.MockTransport(lambda incoming: httpx.Response(429)),
        base_url="http://provider.test/v1/",
    )
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"), http_client=http_client
    )

    with pytest.raises(TransportError) as raised:
        client.complete(request())

    assert raised.value.timeout_seconds is None
    http_client.close()


def _client_for(handler, capture: CapturedLogs | None = None) -> tuple[OpenAiCompatibleClient, httpx.Client]:
    http_client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="http://provider.test/v1/"
    )
    client = OpenAiCompatibleClient(
        OpenAiCompatibleSettings("http://provider.test/v1"),
        http_client=http_client,
        router=None if capture is None else capture.router,
    )
    return client, http_client


def _calls(capture: CapturedLogs) -> list[dict[str, object]]:
    return [entry for entry in capture.entries if entry["event"] == "llm.call"]


def test_successful_call_logs_one_info_line_with_metrics_but_no_text() -> None:
    capture = _capture()
    body = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Geheime Antwort",
                    "reasoning_content": "Geheimes Nachdenken",
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 40,
            "total_tokens": 140,
            "completion_tokens_details": {"reasoning_tokens": 25},
        },
    }
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)

    client.complete(request())

    (entry,) = _calls(capture)
    assert entry["level"] == "info"
    assert entry["call_type"] == "answer"
    assert entry["model"] == "local/story-model"
    assert entry["http_status"] == 200
    assert entry["finish_reason"] == "stop"
    assert entry["prompt_tokens"] == 100
    assert entry["completion_tokens"] == 40
    assert entry["total_tokens"] == 140
    assert entry["reasoning_tokens"] == 25
    assert entry["content_chars"] == len("Geheime Antwort")
    assert entry["reasoning_chars"] == len("Geheimes Nachdenken")
    assert entry["result"] == "ok"
    assert isinstance(entry["duration_ms"], int)
    assert "Geheim" not in repr(capture.entries)
    http_client.close()


def test_unstructured_call_type_and_alternative_reasoning_field() -> None:
    capture = _capture()
    body = {
        "choices": [
            {"message": {"content": "x", "reasoning": "abc"}, "finish_reason": "stop"}
        ]
    }
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)
    plain = ChatRequest(
        model="m", messages=(ChatMessage("user", "u"),), temperature=None, max_tokens=None
    )

    client.complete(plain)

    (entry,) = _calls(capture)
    assert entry["call_type"] == "unstructured"
    assert entry["reasoning_chars"] == 3
    http_client.close()


def test_truncated_while_thinking_is_incomplete_not_empty() -> None:
    capture = _capture()
    body = {
        "choices": [
            {
                "message": {"content": "", "reasoning_content": "denke" * 60},
                "finish_reason": "length",
            }
        ]
    }
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)

    with pytest.raises(TransportError) as failure:
        client.complete(request())

    assert failure.value.kind == TransportErrorKind.INCOMPLETE
    (entry,) = _calls(capture)
    assert entry["level"] == "warning"
    assert entry["result"] == "error"
    assert entry["error_kind"] == "incomplete"
    assert entry["finish_reason"] == "length"
    assert entry["content_chars"] == 0
    assert entry["reasoning_chars"] == 300
    http_client.close()


def test_empty_content_with_stop_is_still_an_invalid_response() -> None:
    capture = _capture()
    body = {"choices": [{"message": {"content": "  "}, "finish_reason": "stop"}]}
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)

    with pytest.raises(TransportError) as failure:
        client.complete(request())

    assert failure.value.kind == TransportErrorKind.INVALID_RESPONSE
    (entry,) = _calls(capture)
    assert entry["error_kind"] == "invalid_response"
    assert entry["content_chars"] == 0
    http_client.close()


def test_http_error_logs_status_and_truncated_provider_text() -> None:
    capture = _capture()
    client, http_client = _client_for(
        lambda incoming: httpx.Response(400, text="Kontext zu lang " + "x" * 1000)
    , capture)

    with pytest.raises(TransportError):
        client.complete(request())

    (entry,) = _calls(capture)
    assert entry["level"] == "warning"
    assert entry["http_status"] == 400
    assert entry["error_kind"] == "invalid_request"
    assert str(entry["provider_error"]).startswith("Kontext zu lang")
    assert len(str(entry["provider_error"])) == 500
    http_client.close()


def test_timeout_logs_a_failed_call_without_status() -> None:
    capture = _capture()

    def handler(incoming: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=incoming)

    client, http_client = _client_for(handler, capture)

    with pytest.raises(TransportError):
        client.complete(request())

    (entry,) = _calls(capture)
    assert entry["http_status"] is None
    assert entry["error_kind"] == "timeout"
    assert entry["result"] == "error"
    http_client.close()


def test_every_call_gets_its_own_call_id_in_log_and_response() -> None:
    capture = _capture()
    client, http_client = _client_for(_handler, capture)

    first = client.complete(request())
    second = client.complete(request())

    ids = [entry["call_id"] for entry in _calls(capture)]
    assert ids == [first.call_id, second.call_id]
    assert first.call_id and first.call_id != second.call_id
    http_client.close()


def test_call_id_is_logged_on_error_paths_too() -> None:
    capture = _capture()
    client, http_client = _client_for(lambda incoming: httpx.Response(429), capture)

    with pytest.raises(TransportError):
        client.complete(request())

    (entry,) = _calls(capture)
    assert entry["call_id"]
    http_client.close()


def _shape_entries(capture: CapturedLogs, event: str) -> list[dict[str, object]]:
    return [entry for entry in capture.analysis.entries if entry["event"] == event]


def _digest(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def test_request_shape_describes_the_prompt_without_any_text() -> None:
    capture = _capture()
    body = {"choices": [{"message": {"role": "assistant", "content": "{}"}, "finish_reason": "stop"}]}
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)
    structured = ChatRequest(
        model="local/story-model",
        messages=(ChatMessage("system", "Geheim-System"), ChatMessage("user", "Geheim-Eingabe!!")),
        temperature=0.5,
        max_tokens=64,
        response_format=request().response_format,
    )

    client.complete(structured)

    (shape,) = _shape_entries(capture, "llm.request_shape")
    (call,) = _calls(capture)
    assert shape["call_id"] == call["call_id"]
    assert shape["model"] == "local/story-model"
    assert shape["temperature"] == 0.5
    assert shape["max_tokens"] == 64
    assert shape["schema_name"] == "answer"
    assert shape["schema_hash"] == _digest(
        json.dumps(structured.response_format.schema, sort_keys=True)  # type: ignore[union-attr]
    )
    assert shape["messages"] == [
        {"role": "system", "chars": 13, "tokens_estimate": 4, "hash": _digest("Geheim-System")},
        {"role": "user", "chars": 16, "tokens_estimate": 4, "hash": _digest("Geheim-Eingabe!!")},
    ]
    assert "Geheim" not in repr(capture.analysis.entries)
    http_client.close()


def test_response_shape_of_a_structured_answer_lists_keys_and_entry_counts() -> None:
    capture = _capture()
    schema = {
        "type": "object",
        "properties": {"items": {"type": "array"}, "note": {"type": "string"}, "gone": {}},
    }
    structured = ChatRequest(
        model="m",
        messages=(ChatMessage("user", "x"),),
        temperature=None,
        max_tokens=None,
        response_format=JsonSchema(name="shape_test", strict=True, schema=schema),
    )
    answer = json.dumps({"items": ["a", "b"], "note": "Geheim", "invented_key": 1})
    body = {"choices": [{"message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}]}
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)

    client.complete(structured)

    (shape,) = _shape_entries(capture, "llm.response_shape")
    assert shape["call_id"] == _calls(capture)[0]["call_id"]
    assert shape["keys_present"] == ["items", "note"]
    assert shape["keys_missing"] == ["gone"]
    assert shape["keys_extra_count"] == 1
    assert shape["field_sizes"] == {"items": 2, "note": 6}
    assert "Geheim" not in repr(capture.analysis.entries)
    assert "invented_key" not in repr(capture.analysis.entries)
    http_client.close()


def test_response_shape_of_a_text_answer_is_only_its_length() -> None:
    capture = _capture()
    body = {"choices": [{"message": {"role": "assistant", "content": "Geheime Antwort"}, "finish_reason": "stop"}]}
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)
    unstructured = ChatRequest(
        model="m", messages=(ChatMessage("user", "x"),), temperature=None, max_tokens=None
    )

    client.complete(unstructured)

    (shape,) = _shape_entries(capture, "llm.response_shape")
    assert shape["chars"] == len("Geheime Antwort")
    assert "keys_present" not in shape
    assert "Geheim" not in repr(capture.analysis.entries)
    http_client.close()


def test_no_response_shape_when_the_call_fails() -> None:
    capture = _capture()
    client, http_client = _client_for(lambda incoming: httpx.Response(500, text="boom"), capture)

    with pytest.raises(TransportError):
        client.complete(request())

    assert _shape_entries(capture, "llm.response_shape") == []
    assert len(_shape_entries(capture, "llm.request_shape")) == 1
    http_client.close()
