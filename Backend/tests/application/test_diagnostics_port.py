from __future__ import annotations

from enum import Enum
from uuid import uuid4

import pytest

from story_game.application.diagnostics import (
    ContentRef,
    EventLevel,
    Ident,
    ModelCallFailed,
    NullDiagnosticsLog,
    ProposalRejected,
    RefShape,
    safe_fields,
)
from story_game.application.llm import LLMError, LLMErrorKind
from story_game.domain import StableId


class Color(Enum):
    RED = "red"


def test_safe_values_are_rendered() -> None:
    uid = uuid4()
    rendered = safe_fields(
        {
            "n": 3,
            "f": 1.5,
            "b": True,
            "none": None,
            "sid": StableId(uid),
            "uuid": uid,
            "enum": Color.RED,
            "ident": Ident("story_generation"),
            "many": (1, Ident("e3"), [2]),
            "ref": ContentRef("abc"),
        }
    )

    assert rendered == {
        "n": 3,
        "f": 1.5,
        "b": True,
        "none": None,
        "sid": str(uid),
        "uuid": str(uid),
        "enum": "red",
        "ident": "story_generation",
        "many": [1, "e3", [2]],
        "ref": "abc",
    }


@pytest.mark.parametrize("bad", ["Anna betritt den Raum", {"a": 1}, object(), ("ok", 1)])
def test_a_plain_str_or_unknown_object_is_a_programming_error(bad: object) -> None:
    with pytest.raises(TypeError):
        safe_fields({"x": bad})


def test_ident_has_a_fixed_pattern() -> None:
    Ident("generate_story.result")
    for bad in ("Anna", "two words", "", "x" * 65, "1abc"):
        with pytest.raises(ValueError):
            Ident(bad)


def test_events_deliver_name_level_and_fields_themselves() -> None:
    failed = ModelCallFailed("story", LLMError(LLMErrorKind.TIMEOUT, "zu lang", True), "r1")
    rejected = ProposalRejected(area="links", ref_shape=RefShape.HANDLE)

    assert (failed.log_name(), failed.log_level()) == ("model_call_failed", EventLevel.WARNING)
    assert failed.log_fields()["run_id"] == "r1"
    assert rejected.log_fields() == {"area": "links", "ref_shape": "handle"}


def test_null_log_returns_distinct_content_refs() -> None:
    log = NullDiagnosticsLog()

    assert log.content("k", text="x") != log.content("k", text="x")
