"""Structure fingerprint of a model answer that failed validation.

Adapters used to swallow the reason an answer was rejected. This helper logs
*why* — as shape only: lengths, character classes, counts, JSON error kind and
position, key names of the top level, and pydantic field paths with error
types. It never logs any text the model wrote, not even an excerpt, so it is
safe for the production log profile (the prompt/response dump stays reserved
for the debug profile).
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from story_game.utils.logging.router import LogRouter

from .log_events import LlmResponseInvalid, emit_operational
from .models import ChatRequest

_NAME_LIMIT = 40
_NAMES_LIMIT = 10
_ERRORS_LIMIT = 20


def log_invalid_response(
    request: ChatRequest,
    text: str,
    error: Exception,
    *,
    call_id: str | None,
    router: LogRouter,
) -> None:
    """Log event ``llm.response_invalid`` for an answer the adapter rejected."""

    fields: dict[str, Any] = {
        "call_id": call_id,
        "call_type": (
            request.response_format.name if request.response_format is not None else "unstructured"
        ),
        "model": request.model,
        "error_class": type(error).__name__,
        "chars": len(text),
        "first_char": _char_class(text.lstrip()[:1]),
        "last_char": _char_class(text.rstrip()[-1:]),
        "think_open_tags": text.count("<think>"),
        "think_close_tags": text.count("</think>"),
        "code_fences": text.count("```"),
    }
    if request.response_format is not None:
        fields.update(_json_fingerprint(text, request.response_format.schema))
    if isinstance(error, ValidationError):
        fields["validation_errors"] = _validation_errors(error)
    emit_operational(router, LlmResponseInvalid(fields))


def json_shape(text: str, schema: dict[str, Any]) -> dict[str, Any]:
    """Structure of a structured answer without any model-written key name.

    Like the fingerprint of an invalid answer, but safe for the analysis
    channel: extra keys are only counted, never named.
    """

    shape = _json_fingerprint(text, schema)
    shape.pop("keys_extra", None)
    return shape


def _char_class(char: str) -> str:
    if not char:
        return "none"
    if char == "{":
        return "open_brace"
    if char == "}":
        return "close_brace"
    if char == "[":
        return "open_bracket"
    if char == "]":
        return "close_bracket"
    if char == "<":
        return "angle"
    if char == "`":
        return "backtick"
    if char.isalpha():
        return "letter"
    if char.isdigit():
        return "digit"
    return "other"


def _json_fingerprint(text: str, schema: dict[str, Any]) -> dict[str, Any]:
    try:
        document = json.loads(text)
    except json.JSONDecodeError as error:
        # ``msg`` is one of the parser's fixed phrases, never input text.
        return {
            "json_error": error.msg,
            "json_error_pos": error.pos,
            "json_length": len(text),
        }
    if not isinstance(document, dict):
        return {"json_error": None, "json_top_level": type(document).__name__}
    expected = list(schema.get("properties", {}))
    present = [key for key in expected if key in document]
    extra = [key for key in document if key not in expected]
    return {
        "json_error": None,
        "keys_present": present,
        "keys_missing": [key for key in expected if key not in document],
        "keys_extra": [_clip(key) for key in extra[:_NAMES_LIMIT]],
        "keys_extra_count": len(extra),
        "field_sizes": {key: _size(document[key]) for key in present},
    }


def _size(value: object) -> str | int:
    if isinstance(value, str):
        return len(value)
    if isinstance(value, (list, dict)):
        return len(value)
    return type(value).__name__


def _validation_errors(error: ValidationError) -> list[dict[str, str]]:
    details = error.errors(include_input=False, include_context=False, include_url=False)
    return [
        {
            "path": ".".join(_clip(str(part)) for part in detail["loc"]),
            "type": detail["type"],
        }
        for detail in details[:_ERRORS_LIMIT]
    ]


def _clip(name: str) -> str:
    return name if len(name) <= _NAME_LIMIT else name[:_NAME_LIMIT] + "…"


__all__ = ["log_invalid_response"]
