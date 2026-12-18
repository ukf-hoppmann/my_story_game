"""Analysis-channel line about the *shape* of a model's thinking (TASK-084).

``llm.reasoning_shape`` tells how a model ponders — length, repetition, loops,
revisions, which schema keys and handles it circles around — without keeping
any of the thinking text. The line carries only numbers, key names of the
requested schema, the fixed marker words below and handles (``e3``, ``l5``,
``f13``). Repetition is found by comparing hashes inside this module; the
hashes themselves are never logged. The line goes to the analysis channel only.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from typing import Any

from story_game.utils.logging.router import LogChannel, LogLevel, LogRouter

from .models import ChatRequest

_SHINGLE_WORDS = 8
_QUARTERS = 4

# Fixed words that signal second thoughts. Compared case-insensitively on
# whole words; tune with real data (see TASK-084 notes).
REVISION_MARKERS = (
    "wait", "but", "actually", "hmm", "however", "alternatively",
    "warte", "aber", "moment", "doch", "eigentlich", "allerdings",
)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")
_WORD = re.compile(r"\w+")
_HANDLE = re.compile(r"(?<![A-Za-z0-9_])([elf])(\d+)(?![A-Za-z0-9_])")
_BRACE_LINE = re.compile(r"^[ \t]*\{", re.MULTILINE)


def _digest(text: str) -> bytes:
    return hashlib.sha256(text.encode("utf-8")).digest()


def schema_property_names(schema: Any) -> list[str]:
    """Property names of a JSON schema, recursively, first occurrence order."""

    names: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "properties" and isinstance(value, dict):
                    for name, child in value.items():
                        if name not in names:
                            names.append(name)
                        walk(child)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(schema)
    return names


def _count_word(text: str, word: str) -> int:
    return len(re.findall(rf"(?<![A-Za-z0-9_]){re.escape(word)}(?![A-Za-z0-9_])", text))


def _round(value: float) -> float:
    return round(value, 3)


def _sentences(text: str) -> list[tuple[int, str]]:
    """Sentences with their start offset in ``text``."""

    found: list[tuple[int, str]] = []
    start = 0
    for match in [*_SENTENCE_SPLIT.finditer(text), None]:
        end = len(text) if match is None else match.start()
        piece = text[start:end]
        if piece.strip():
            found.append((start + len(piece) - len(piece.lstrip()), piece))
        if match is not None:
            start = match.end()
    return found


def _shingle_share(text: str) -> float:
    words = [word.lower() for word in _WORD.findall(text)]
    total = len(words) - _SHINGLE_WORDS + 1
    if total <= 0:
        return 0.0
    seen: set[bytes] = set()
    repeated = 0
    for index in range(total):
        digest = _digest(" ".join(words[index : index + _SHINGLE_WORDS]))
        if digest in seen:
            repeated += 1
        seen.add(digest)
    return _round(repeated / total)


def measure_reasoning(text: str, schema: dict[str, Any] | None) -> dict[str, Any]:
    """Numbers about ``text``; never any of its words (see module docstring)."""

    chars = len(text)
    handle_positions = [(m.start(), m.group(1), m.group(0)) for m in _HANDLE.finditer(text)]

    seen: set[bytes] = set()
    occurrences: Counter[bytes] = Counter()
    per_quarter = [{"sentences": 0, "repeated": 0, "handles": 0} for _ in range(_QUARTERS)]
    repeated_sentences = 0
    sentences = _sentences(text)
    for offset, sentence in sentences:
        digest = _digest(" ".join(sentence.lower().split()))
        quarter = per_quarter[min(_QUARTERS - 1, offset * _QUARTERS // chars)]
        quarter["sentences"] += 1
        if digest in seen:
            repeated_sentences += 1
            quarter["repeated"] += 1
        seen.add(digest)
        occurrences[digest] += 1
    for position, _kind, _handle in handle_positions:
        per_quarter[min(_QUARTERS - 1, position * _QUARTERS // chars)]["handles"] += 1

    count = len(sentences)
    names = schema_property_names(schema) if schema is not None else []
    schema_keys = {name: n for name in names if (n := _count_word(text, name)) > 0}
    kinds = Counter(kind for _, kind, _ in handle_positions)
    markers = {word: n for word in REVISION_MARKERS
               if (n := len(re.findall(rf"\b{word}\b", text, re.IGNORECASE))) > 0}
    quoted_first_key = text.count(f'"{names[0]}"') if names else 0

    return {
        "chars": chars,
        "paragraphs": len([p for p in _PARAGRAPH_SPLIT.split(text) if p.strip()]),
        "sentences": count,
        "repeated_sentences": repeated_sentences,
        "repeated_share": _round(repeated_sentences / count) if count else 0.0,
        "max_sentence_repeats": max(occurrences.values(), default=0),
        "repeated_shingle_share": _shingle_share(text),
        "quarters": [
            {
                "repeated_share": _round(q["repeated"] / q["sentences"]) if q["sentences"] else 0.0,
                "handles": q["handles"],
            }
            for q in per_quarter
        ],
        "schema_keys": schema_keys,
        "handles": {
            "e": kinds["e"],
            "l": kinds["l"],
            "f": kinds["f"],
            "total": len(handle_positions),
            "distinct": len({handle for _, _, handle in handle_positions}),
        },
        "revision_markers": {"total": sum(markers.values()), "by_word": markers},
        # A draft of the answer inside the thinking: a line starting with ``{``
        # or the first schema key in quotes; the larger count avoids counting
        # one draft twice.
        "json_drafts": max(len(_BRACE_LINE.findall(text)), quoted_first_key),
    }


def _reasoning_of(document: object) -> tuple[str | None, str | None, int | None]:
    """Thinking text, finish reason and reasoning tokens of a raw response."""

    if not isinstance(document, dict):
        return None, None, None
    choices = document.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return None, None, None
    choice = choices[0]
    message = choice.get("message")
    text = None
    if isinstance(message, dict):
        for key in ("reasoning_content", "reasoning"):
            value = message.get(key)
            if isinstance(value, str) and value.strip():
                text = value
                break
    usage = document.get("usage")
    details = usage.get("completion_tokens_details") if isinstance(usage, dict) else None
    tokens = details.get("reasoning_tokens") if isinstance(details, dict) else None
    if isinstance(tokens, bool) or not isinstance(tokens, int):
        tokens = None
    finish = choice.get("finish_reason")
    return text, finish if isinstance(finish, str) else None, tokens


def trace_reasoning_shape(
    router: LogRouter, request: ChatRequest, document: object, *, call_id: str
) -> None:
    """Write ``llm.reasoning_shape`` when the response carries thinking text."""

    if not router.has_sinks(LogChannel.ANALYSIS):
        # Profile ``prod``: nothing would be written, so nothing is measured.
        return
    text, finish_reason, tokens = _reasoning_of(document)
    if text is None:
        return
    schema = request.response_format
    router.emit(
        LogChannel.ANALYSIS,
        "llm.reasoning_shape",
        LogLevel.DEBUG,
        call_id=call_id,
        schema_name=None if schema is None else schema.name,
        finish_reason=finish_reason,
        tokens=tokens,
        **measure_reasoning(text, None if schema is None else schema.schema),
    )


__all__ = ["REVISION_MARKERS", "measure_reasoning", "schema_property_names", "trace_reasoning_shape"]
