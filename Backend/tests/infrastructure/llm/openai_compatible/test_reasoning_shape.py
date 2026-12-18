from __future__ import annotations

import json

import httpx
import pytest

from story_game.infrastructure.llm.openai_compatible.errors import (
    TransportError,
    TransportErrorKind,
)
from story_game.infrastructure.llm.openai_compatible.models import (
    ChatMessage,
    ChatRequest,
    JsonSchema,
)
from story_game.infrastructure.llm.openai_compatible.reasoning_shape import (
    measure_reasoning,
    schema_property_names,
)
from tests.infrastructure.llm.openai_compatible.test_client import _client_for
from tests.infrastructure.log_capture import CapturedLogs

SCHEMA = {
    "type": "object",
    "properties": {
        "added_links": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"evidence": {"type": "string"}, "kind": {"type": "string"}},
            },
        },
        "new_entities": {"type": "array"},
    },
}


def test_schema_property_names_are_collected_recursively_in_order() -> None:
    assert schema_property_names(SCHEMA) == ["added_links", "evidence", "kind", "new_entities"]


def test_counts_paragraphs_and_sentences() -> None:
    text = "Erster Satz. Zweiter Satz!\n\nDritter Satz?\n\nVierter."

    shape = measure_reasoning(text, None)

    assert shape["chars"] == len(text)
    assert shape["paragraphs"] == 3
    assert shape["sentences"] == 4
    assert shape["repeated_sentences"] == 0
    assert shape["repeated_share"] == 0.0
    assert shape["max_sentence_repeats"] == 1


def test_repeated_sentences_are_normalised_and_counted() -> None:
    text = "Ich prüfe das. ICH   prüfe das. Etwas anderes. ich prüfe das."

    shape = measure_reasoning(text, None)

    assert shape["sentences"] == 4
    assert shape["repeated_sentences"] == 2
    assert shape["repeated_share"] == 0.5
    assert shape["max_sentence_repeats"] == 3


def test_loop_only_in_the_last_quarter_shows_in_quarters() -> None:
    unique = " ".join(f"Satz Nummer {i} steht allein hier." for i in range(30))
    loop = " ".join(["Ich drehe mich im Kreis e1."] * 12)

    shape = measure_reasoning(unique + " " + loop, None)

    first, _, _, last = shape["quarters"]
    assert first["repeated_share"] == 0.0
    assert last["repeated_share"] > 0.8
    assert first["handles"] == 0
    assert last["handles"] > 0


def test_repeated_shingles_detect_loops_without_sentence_boundaries() -> None:
    words = " ".join(f"w{i}" for i in range(20))
    looping = (words + " ") * 3

    assert measure_reasoning(looping, None)["repeated_shingle_share"] > 0.5
    assert measure_reasoning(words, None)["repeated_shingle_share"] == 0.0
    assert measure_reasoning("zu kurz", None)["repeated_shingle_share"] == 0.0


def test_schema_keys_count_nested_names_and_skip_unused_ones() -> None:
    text = "Ich fülle added_links, dann evidence, evidence und noch evidence_x. evidence"

    shape = measure_reasoning(text, SCHEMA)

    assert shape["schema_keys"] == {"added_links": 1, "evidence": 3}
    assert measure_reasoning(text, None)["schema_keys"] == {}


def test_handles_are_counted_by_kind_and_distinct() -> None:
    shape = measure_reasoning("e1 und e1, e2 trifft l3; f9 f9 f9. Wort e12x l.", None)

    assert shape["handles"] == {"e": 3, "l": 1, "f": 3, "total": 7, "distinct": 4}


def test_revision_markers_count_total_and_per_word() -> None:
    shape = measure_reasoning("Wait, but actually... Hmm. Wait! Aber doch. Butter.", None)

    assert shape["revision_markers"]["total"] == 7
    assert shape["revision_markers"]["by_word"] == {
        "wait": 2, "but": 1, "actually": 1, "hmm": 1, "aber": 1, "doch": 1,
    }


def test_json_drafts_count_brace_lines_and_quoted_first_key() -> None:
    text = 'Entwurf:\n{\n  "added_links": []\n}\nNoch einer\n{"added_links": [1]}'

    assert measure_reasoning(text, SCHEMA)["json_drafts"] == 2
    assert measure_reasoning("kein Entwurf", SCHEMA)["json_drafts"] == 0


def _request() -> ChatRequest:
    return ChatRequest(
        model="m",
        messages=(ChatMessage("user", "x"),),
        temperature=None,
        max_tokens=8,
        response_format=JsonSchema(name="turn_extraction", strict=True, schema=SCHEMA),
    )


def _lines(capture: CapturedLogs) -> list[dict[str, object]]:
    return [e for e in capture.analysis.entries if e["event"] == "llm.reasoning_shape"]


def test_length_cutoff_with_empty_content_still_writes_the_line_and_raises() -> None:
    capture = CapturedLogs()
    body = {
        "choices": [
            {
                "message": {"role": "assistant", "content": "", "reasoning_content": "Ich denke. Ich denke."},
                "finish_reason": "length",
            }
        ],
        "usage": {"completion_tokens_details": {"reasoning_tokens": 77}},
    }
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)

    with pytest.raises(TransportError) as raised:
        client.complete(_request())

    assert raised.value.kind is TransportErrorKind.INCOMPLETE
    (line,) = _lines(capture)
    assert line["schema_name"] == "turn_extraction"
    assert line["finish_reason"] == "length"
    assert line["tokens"] == 77
    assert line["repeated_sentences"] == 1
    calls = [e for e in capture.entries if e["event"] == "llm.call"]
    assert line["call_id"] == calls[0]["call_id"]
    http_client.close()


def test_reasoning_falls_back_to_reasoning_and_no_text_means_no_line() -> None:
    capture = CapturedLogs()
    answer = {"role": "assistant", "content": "{}"}
    bodies = [
        {"choices": [{"message": answer | {"reasoning": "Nur Denken."}, "finish_reason": "stop"}]},
        {"choices": [{"message": answer, "finish_reason": "stop"}]},
        {"choices": [{"message": answer | {"reasoning_content": "  "}, "finish_reason": "stop"}]},
    ]
    iterator = iter(bodies)
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=next(iterator)), capture)

    for _ in bodies:
        client.complete(_request())

    (line,) = _lines(capture)
    assert line["chars"] == len("Nur Denken.")
    assert line["tokens"] is None
    http_client.close()


def test_reasoning_text_never_reaches_the_line() -> None:
    capture = CapturedLogs()
    thinking = (
        "Zorgwin der Schmied schwört Rache am Hafenmeister Quillbert. "
        "Zorgwin der Schmied schwört Rache am Hafenmeister Quillbert. "
        'Wait, {"added_links": []} mit e4 und l7.'
    )
    body = {
        "choices": [
            {"message": {"role": "assistant", "content": "{}", "reasoning_content": thinking},
             "finish_reason": "stop"}
        ]
    }
    client, http_client = _client_for(lambda incoming: httpx.Response(200, json=body), capture)

    client.complete(_request())

    (line,) = _lines(capture)
    dumped = json.dumps(line)
    for secret in ("Zorgwin", "Quillbert", "Schmied", "Rache", "Hafenmeister"):
        assert secret not in dumped
    assert line["handles"]["distinct"] == 2
    assert "reasoning_shape" not in repr(capture.operational.entries)
    http_client.close()


def test_without_analysis_sink_nothing_is_measured(monkeypatch: pytest.MonkeyPatch) -> None:
    from story_game.infrastructure.llm.openai_compatible import reasoning_shape
    from story_game.utils.logging.router import LogRouter

    def fail(*_args: object, **_kwargs: object) -> dict[str, object]:
        raise AssertionError("measured although no analysis sink exists")

    monkeypatch.setattr(reasoning_shape, "measure_reasoning", fail)
    document = {"choices": [{"message": {"reasoning_content": "Denken."}, "finish_reason": "stop"}]}

    reasoning_shape.trace_reasoning_shape(LogRouter.silent(), _request(), document, call_id="c")
