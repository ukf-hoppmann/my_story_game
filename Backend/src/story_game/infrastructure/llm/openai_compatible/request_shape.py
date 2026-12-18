"""Analysis-channel lines about the *shape* of a model call (TASK-076).

``llm.request_shape`` describes the prompt of one call and ``llm.response_shape``
the structure of a successful answer. Both carry only sizes, counts, key names
of the requested schema and short hashes over whole messages — never message
text, never a name the model wrote. They go to the analysis channel only.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any

from story_game.utils.logging.router import LogChannel, LogLevel, LogRouter

from .models import ChatRequest
from .response_fingerprint import json_shape

_HASH_LENGTH = 12
_CHARS_PER_TOKEN = 4


def short_hash(text: str) -> str:
    """First 12 hex characters of the SHA-256 of ``text``."""

    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:_HASH_LENGTH]


def estimate_tokens(chars: int) -> int:
    """Rough token estimate: characters / 4, rounded up."""

    return math.ceil(chars / _CHARS_PER_TOKEN)


def trace_request_shape(router: LogRouter, request: ChatRequest, *, call_id: str) -> None:
    schema = request.response_format
    router.emit(
        LogChannel.ANALYSIS,
        "llm.request_shape",
        LogLevel.DEBUG,
        call_id=call_id,
        model=request.model,
        temperature=request.temperature,
        max_tokens=request.max_tokens,
        schema_name=None if schema is None else schema.name,
        schema_hash=(
            None if schema is None else short_hash(json.dumps(schema.schema, sort_keys=True))
        ),
        messages=[
            {
                "role": message.role,
                "chars": len(message.content),
                "tokens_estimate": estimate_tokens(len(message.content)),
                "hash": short_hash(message.content),
            }
            for message in request.messages
        ],
    )


def trace_response_shape(
    router: LogRouter, request: ChatRequest, text: str, *, call_id: str
) -> None:
    fields: dict[str, Any] = {"call_id": call_id}
    if request.response_format is None:
        fields["chars"] = len(text)
    else:
        fields.update(json_shape(text, request.response_format.schema))
    router.emit(LogChannel.ANALYSIS, "llm.response_shape", LogLevel.DEBUG, **fields)


__all__ = ["estimate_tokens", "short_hash", "trace_request_shape", "trace_response_shape"]
