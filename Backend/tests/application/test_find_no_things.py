from __future__ import annotations

from story_game.application.llm import (
    CandidateEntity,
    CandidateItemType,
    TurnChangeCandidate,
)
from story_game.application.world_approval.find_no_things import (
    FindNoThings,
    FindNoThingsRequest,
)
from story_game.domain import EntityKind


def _item(ref, item_type):
    return CandidateEntity(ref, EntityKind.ITEM, ref, item_type=item_type)


CANDIDATE = TurnChangeCandidate(
    new_entities=(
        _item("thing", CandidateItemType.THING),
        _item("smell", CandidateItemType.EFFECT),
        _item("unsaid", None),
        _item("page", CandidateItemType.PART),
    )
)


def test_what_the_model_calls_no_thing_is_named() -> None:
    assert FindNoThings().apply(FindNoThingsRequest(CANDIDATE)).data == {1, 3}


def test_an_item_left_out_already_is_not_named_again() -> None:
    request = FindNoThingsRequest(CANDIDATE, frozenset({1}))

    assert FindNoThings().apply(request).data == {3}
