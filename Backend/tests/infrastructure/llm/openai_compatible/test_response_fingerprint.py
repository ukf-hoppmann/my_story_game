from __future__ import annotations

import logging

import structlog
from structlog.testing import LogCapture

from story_game.infrastructure.llm.openai_compatible.models import (
    ChatMessage,
    ChatRequest,
    JsonSchema,
)
from story_game.infrastructure.llm.openai_compatible.narration_wire import (
    WireNarrationWithOptions,
)
from story_game.infrastructure.llm.openai_compatible.response_fingerprint import (
    log_invalid_response,
)

SCHEMA = {
    "type": "object",
    "properties": {"narration": {"type": "string"}, "continuation_options": {"type": "array"}},
}


def _request(*, structured: bool = True) -> ChatRequest:
    return ChatRequest(
        model="m",
        messages=(ChatMessage("user", "Geheimer Prompt"),),
        temperature=None,
        max_tokens=None,
        response_format=JsonSchema("story_generation", True, SCHEMA) if structured else None,
    )


def _capture() -> LogCapture:
    capture = LogCapture()
    structlog.configure(
        processors=[capture],
        wrapper_class=structlog.make_filtering_bound_logger(logging.DEBUG),
    )
    return capture


def _log(text: str, error: Exception | None = None, *, structured: bool = True) -> dict:
    capture = _capture()
    log_invalid_response(_request(structured=structured), text, error or ValueError("x"), call_id=None)
    (entry,) = capture.entries
    assert entry["event"] == "llm.response_invalid"
    assert entry["log_level"] == "warning"
    return entry


def test_prose_with_think_tags_and_fence_is_described_by_shape_only() -> None:
    text = "<think>Geheim</think>\n```json\n{\"narration\": \"Geheim\"}\n```"

    entry = _log(text)

    assert entry["call_type"] == "story_generation"
    assert entry["chars"] == len(text)
    assert entry["first_char"] == "angle"
    assert entry["last_char"] == "backtick"
    assert entry["think_open_tags"] == 1
    assert entry["think_close_tags"] == 1
    assert entry["code_fences"] == 2
    assert entry["json_error"] == "Expecting value"
    assert entry["json_error_pos"] == 0
    assert "Geheim" not in repr(entry)


def test_truncated_json_reports_error_kind_position_and_length() -> None:
    text = '{"narration": "abc'

    entry = _log(text)

    assert entry["json_error"].startswith("Unterminated string")
    assert entry["json_error_pos"] == 14
    assert entry["json_length"] == len(text)
    assert entry["first_char"] == "open_brace"
    assert entry["last_char"] == "letter"


def test_top_level_keys_and_field_sizes_are_listed_without_values() -> None:
    text = '{"narration": "Hallo", "continuation_options": [], "x" : 1, "' + "k" * 60 + '": 2}'

    entry = _log(text)

    assert entry["keys_present"] == ["narration", "continuation_options"]
    assert entry["keys_missing"] == []
    assert entry["keys_extra"] == ["x", "k" * 40 + "…"]
    assert entry["keys_extra_count"] == 2
    assert entry["field_sizes"] == {"narration": 5, "continuation_options": 0}


def test_missing_keys_are_named() -> None:
    entry = _log('{"narration": "Hallo"}')

    assert entry["keys_missing"] == ["continuation_options"]


def test_pydantic_errors_become_path_and_type_without_values() -> None:
    try:
        WireNarrationWithOptions.model_validate_json(
            '{"narration": "Geheimtext", "continuation_options": [1], "extra": "Geheim"}'
        )
    except ValueError as error:
        entry = _log('{"narration": "Geheimtext"}', error)

    assert entry["error_class"] == "ValidationError"
    assert {"path": "continuation_options.0", "type": "string_type"} in entry["validation_errors"]
    assert {"path": "extra", "type": "extra_forbidden"} in entry["validation_errors"]
    assert "Geheim" not in repr(entry)


def test_unstructured_call_gets_no_json_analysis() -> None:
    entry = _log("Geheim", structured=False)

    assert entry["call_type"] == "unstructured"
    assert "json_error" not in entry
    assert entry["first_char"] == "letter"


def test_empty_text() -> None:
    entry = _log("")

    assert entry["first_char"] == "none"
    assert entry["last_char"] == "none"


def test_invalid_response_carries_the_call_id_of_its_call() -> None:
    capture = _capture()

    log_invalid_response(_request(), "kein JSON", ValueError("x"), call_id="call-42")

    (entry,) = capture.entries
    assert entry["call_id"] == "call-42"
