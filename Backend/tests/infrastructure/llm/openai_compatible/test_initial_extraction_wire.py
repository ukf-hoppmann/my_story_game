from __future__ import annotations

import json

import pytest

from tests.infrastructure.log_capture import CapturedLogs
from story_game.application.llm import CandidateConditionLifetime
from story_game.utils.logging.router import LogRouter
from story_game.domain import RelationKind
from story_game.infrastructure.llm.openai_compatible.initial_extraction_wire import (
    parse_response,
)


def _capture() -> CapturedLogs:
    return CapturedLogs()


def _candidate_json(*, link_kind: str, quantity: int | None) -> str:
    return json.dumps(
        {
            "entities": [
                {
                    "local_ref": "maren",
                    "kind": "character",
                    "label": "Maren",
                    "description": "",
                    "conditions": [],
                    "aliases": [],
                },
                {
                    "local_ref": "kerker",
                    "kind": "location",
                    "label": "Kerker",
                    "description": "",
                    "conditions": [],
                    "aliases": [],
                },
            ],
            "links": [
                {
                    "source_ref": "maren",
                    "target_ref": "kerker",
                    "kind": link_kind,
                    "quantity": quantity,
                    "description": "",
                }
            ],
            "facts": [],
            "scene_refs": ["kerker"],
            "suggested_title": "Der Kerker",
        }
    )


def test_a_stray_quantity_on_a_located_in_link_is_dropped_and_logged() -> None:
    capture = _capture()

    candidate = parse_response(
        _candidate_json(link_kind="located_in", quantity=1), call_id="call-9", router=capture.router
    )

    assert candidate.links[0].kind is RelationKind.LOCATED_IN
    assert candidate.links[0].quantity is None
    (dropped,) = [
        e for e in capture.entries if e["event"] == "openai_compatible.link_quantity_dropped"
    ]
    assert dropped["call_id"] == "call-9"


def test_quantity_is_kept_for_a_possesses_link() -> None:
    candidate = parse_response(
        _candidate_json(link_kind="possesses", quantity=2), call_id=None, router=LogRouter.silent()
    )

    assert candidate.links[0].kind is RelationKind.POSSESSES
    assert candidate.links[0].quantity == 2


def test_a_condition_of_the_opening_states_how_long_it_lasts() -> None:
    answer = json.loads(_candidate_json(link_kind="knows", quantity=None))
    answer["links"] = []
    answer["entities"][0]["conditions"] = [
        {"name": "kniet", "description": "", "lifetime": "momentan"},
        {"name": "verletzt", "description": "", "lifetime": "anhaltend"},
    ]

    candidate = parse_response(json.dumps(answer), call_id=None, router=LogRouter.silent())

    assert [c.lifetime for c in candidate.entities[0].conditions] == [
        CandidateConditionLifetime.MOMENTARY,
        CandidateConditionLifetime.LASTING,
    ]


def test_a_condition_without_a_lifetime_is_rejected() -> None:
    answer = json.loads(_candidate_json(link_kind="knows", quantity=None))
    answer["entities"][0]["conditions"] = [{"name": "kniet", "description": ""}]

    with pytest.raises(ValueError):
        parse_response(json.dumps(answer), call_id=None, router=LogRouter.silent())
