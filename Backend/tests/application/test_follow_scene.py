"""A being that loses its place without a new one follows the scene."""

from __future__ import annotations

import pytest

from story_game.application.diagnostics import CleanCause, DropCause
from story_game.application.world_approval.follow_scene import FollowScene, FollowSceneRequest
from story_game.application.llm import (
    CandidateEntity,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    ExtractionPart,
    TurnChangeCandidate,
)
from story_game.application.merge_extraction_parts import (
    MergeExtractionParts,
    MergeExtractionPartsRequest,
    PartCandidate,
)
from story_game.domain import EntityKind, RelationKind, WorldState
from tests.application.fixed_rules_world import (
    BOOK,
    BRIN,
    HALL,
    HANDLES,
    LINK_HANDLES,
    WOLF,
    YARD,
    Approval,
    world,
)
from tests.ids import sid

STREET = CandidateEntity("n1", EntityKind.LOCATION, "Straße (vor dem Gasthaus)")
LEAVE = (CandidateRemoval("l1", "tritt hinaus"), CandidateRemoval("l2", "trottet hinterher"))


def scene(*references: str) -> tuple[CandidateSceneReference, ...]:
    return tuple(CandidateSceneReference(item) for item in references)


def place(state: WorldState, entity_id) -> list:
    return [
        link.target_id
        for link in state.active_links
        if link.kind is RelationKind.LOCATED_IN and link.source_id == entity_id
    ]


def label(state: WorldState, entity_id) -> str:
    return state.entity(entity_id).label


def leaving(**more) -> TurnChangeCandidate:
    return TurnChangeCandidate(
        **{"new_entities": (STREET,), "removed_links": LEAVE, "scene": scene("n1"), **more}
    )


def test_everyone_who_left_is_at_the_new_scene() -> None:
    approval = Approval(leaving())
    state = approval.state()

    assert [label(state, item) for item in state.scene_location_ids] == [STREET.label]
    for being in (BRIN, WOLF):
        assert [label(state, item) for item in place(state, being)] == [STREET.label]
    assert approval.dropped == []


def test_the_completed_move_is_reported_without_text() -> None:
    approval = Approval(leaving())

    assert approval.cleaned == [
        ("removed_links", 0, CleanCause.FOLLOWED_SCENE, 1),
        ("removed_links", 1, CleanCause.FOLLOWED_SCENE, 1),
    ]
    approval.assert_no_text_logged("Straße", "Brin", "hinaus")


def test_scene_facts_end_with_the_change() -> None:
    state = Approval(leaving()).state()

    assert sid("f-fire") not in {fact.id for fact in state.active_facts}


def test_a_known_place_works_the_same_way() -> None:
    state = Approval(leaving(new_entities=(), scene=scene("e5"))).state()

    assert place(state, BRIN) == place(state, WOLF) == [YARD]


def test_an_unchanged_scene_keeps_the_last_place() -> None:
    approval = Approval(leaving(new_entities=(), scene=scene("e4")))

    assert place(approval.state(), BRIN) == [HALL]
    assert approval.dropped == [
        ("removed_links", 0, DropCause.LOCATION_WITHOUT_SUCCESSOR),
        ("removed_links", 1, DropCause.LOCATION_WITHOUT_SUCCESSOR),
    ]
    assert approval.cleaned == []


def test_without_a_scene_the_last_place_stays() -> None:
    assert place(Approval(leaving(scene=())).state(), BRIN) == [HALL]


def test_a_named_new_place_wins_over_the_scene() -> None:
    state = Approval(
        leaving(added_links=(CandidateLink("e1", "e5", RelationKind.LOCATED_IN),))
    ).state()

    assert place(state, BRIN) == [YARD]
    assert [label(state, item) for item in place(state, WOLF)] == [STREET.label]


def test_a_new_place_nobody_can_resolve_counts_as_none() -> None:
    approval = Approval(
        leaving(added_links=(CandidateLink("e1", "Straße", RelationKind.LOCATED_IN),))
    )

    assert [label(approval.state(), i) for i in place(approval.state(), BRIN)] == [STREET.label]
    assert approval.dropped == [("added_links", 0, DropCause.UNKNOWN_REFERENCE)]


def test_the_first_location_of_the_scene_counts() -> None:
    state = Approval(leaving(new_entities=(), scene=scene("e2", "nirgends", "e5", "e4"))).state()

    assert place(state, BRIN) == [YARD]


def test_when_the_new_scene_falls_everything_stays() -> None:
    # Two new entities with the same local reference are both unusable.
    twice = CandidateEntity("n1", EntityKind.LOCATION, "Gasse")
    approval = Approval(leaving(new_entities=(STREET, twice)))

    assert place(approval.state(), BRIN) == [HALL]
    assert approval.state().scene_location_ids == (HALL,)


def test_items_do_not_follow() -> None:
    state = Approval(leaving(removed_links=(CandidateRemoval("l3"),))).state()

    # The book stays where it was (STORY-024), it does not go with the scene.
    assert place(state, BOOK) != [state.scene_location_ids[0]]


def test_who_is_not_said_to_leave_stays() -> None:
    state = Approval(leaving(removed_links=LEAVE[:1])).state()

    assert place(state, WOLF) == [HALL]


def test_a_redirected_scene_that_is_the_old_place_changes_nothing() -> None:
    again = CandidateEntity("n1", EntityKind.LOCATION, "halle")

    assert place(Approval(leaving(new_entities=(again,))).state(), BRIN) == [HALL]


E, R, F = ExtractionPart.ENTITIES, ExtractionPart.RELATIONS, ExtractionPart.FACTS


@pytest.mark.parametrize("groups", [((E, R, F),), ((E, R), (F,)), ((E,), (R,), (F,))])
def test_it_works_for_every_number_of_calls(groups) -> None:
    whole = leaving()
    merged = MergeExtractionParts().apply(
        MergeExtractionPartsRequest(
            tuple(PartCandidate(group, whole) for group in groups), frozenset(HANDLES)
        )
    ).data
    state = Approval(merged).state()

    assert [label(state, item) for item in place(state, BRIN)] == [STREET.label]


def test_the_step_only_completes_the_proposal() -> None:
    candidate = leaving()
    result = FollowScene().apply(
        FollowSceneRequest(world(), candidate, {**HANDLES, "n1": sid("street")}, LINK_HANDLES)
    ).data

    assert result.followed == (0, 1)
    assert result.candidate.added_links == (
        CandidateLink("e1", "n1", RelationKind.LOCATED_IN, evidence="tritt hinaus"),
        CandidateLink("e3", "n1", RelationKind.LOCATED_IN, evidence="trottet hinterher"),
    )
    assert result.candidate.removed_links == candidate.removed_links
