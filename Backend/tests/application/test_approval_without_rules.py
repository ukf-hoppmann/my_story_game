"""Each omissible rule can be left out of the wiring; the world stays valid."""

from __future__ import annotations

from itertools import count

import pytest

from story_game.application.diagnostics import ProposalOrigin
from story_game.application.llm import (
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateItemType,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    TurnChangeCandidate,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChangesRequest,
)
from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.domain import EntityKind, RelationKind, StorySequence, WorldState
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.application.fixed_rules_world import (
    FACT_HANDLES,
    HANDLES,
    LINK_HANDLES,
    world,
)
from tests.ids import sid


def _item(ref, label, **more):
    return CandidateEntity(ref, EntityKind.ITEM, label, **more)


def _named(handle, name):
    return CandidateEntityUpdate(handle, (), (), new_name=name)


# Per rule a candidate it acts on.
CASES = {
    "text_handles": TurnChangeCandidate(added_facts=(CandidateFact("e1: Es regnet."),)),
    "body_parts": TurnChangeCandidate(new_entities=(_item("n1", "Brins Hand"),)),
    "deactivations": TurnChangeCandidate(
        added_links=(CandidateLink("e1", "e6", RelationKind.POSSESSES),),
        deactivated_entities=(CandidateRemoval("e6"),),
    ),
    "redirect_duplicates": TurnChangeCandidate(
        new_entities=(CandidateEntity("n1", EntityKind.LOCATION, "Halle"),)
    ),
    "no_things": TurnChangeCandidate(
        new_entities=(_item("n1", "Seite", item_type=CandidateItemType.PART),)
    ),
    "follow_scene": TurnChangeCandidate(
        removed_links=(CandidateRemoval("l1"),),
        scene=(CandidateSceneReference("e5"),),
    ),
    "last_location": TurnChangeCandidate(removed_links=(CandidateRemoval("l1"),)),
    "equal_entry": TurnChangeCandidate(
        added_facts=(
            CandidateFact("Im Kamin brennt ein Feuer.", lifetime=CandidateLifetime.SCENE),
        )
    ),
    "scene_fact_expiry": TurnChangeCandidate(scene=(CandidateSceneReference("e5"),)),
    "one_whereabouts": TurnChangeCandidate(
        added_links=(CandidateLink("e7", "e5", RelationKind.LOCATED_IN),),
    ),
    "only_mentioned": TurnChangeCandidate(new_entities=(_item("n1", "Brot"),)),
    "item_places": TurnChangeCandidate(
        added_links=(CandidateLink("e6", "e7", RelationKind.LOCATED_IN),),
    ),
    "place_new_items": TurnChangeCandidate(new_entities=(_item("n1", "Beutel"),)),
    "scene_item_expiry": TurnChangeCandidate(scene=(CandidateSceneReference("e5"),)),
    "name_characters": TurnChangeCandidate(
        entity_updates=(_named("e1", "Mira"),)
    ),
}


def _approve(candidate: TurnChangeCandidate, **rules):
    numbers = count(1)
    changes = build_approve_world_changes(
        lambda: sid(f"id-{next(numbers)}"), FakeDiagnosticsLog(), **rules
    ).apply(
        ApproveWorldChangesRequest(
            world=world(),
            candidate=candidate,
            origin=ProposalOrigin.TURN,
            entity_handles=HANDLES,
            link_handles=LINK_HANDLES,
            fact_handles=FACT_HANDLES,
            sequence=StorySequence(3),
            narration="„Ich bringe dir Brot.“",
        )
    ).data
    state: WorldState = world()
    for item in changes.operations:
        state = state.apply_operation(item.operation)  # raises when invalid
    for operation in changes.expired:
        state = state.apply_operation(operation)
    return changes, state


@pytest.mark.parametrize("rule", CASES)
def test_the_approval_without_a_rule_yields_a_valid_world(rule: str) -> None:
    with_all, state_with_all = _approve(CASES[rule])
    without, state = _approve(CASES[rule], **{rule: None})

    assert isinstance(state, WorldState)
    # The case really depends on the rule.
    assert (without.dropped, state) != (with_all.dropped, state_with_all)


def test_a_name_keeps_the_former_label_without_the_redirect() -> None:
    changes, state = _approve(CASES["name_characters"], redirect_duplicates=None)

    character = state.entity(HANDLES["e1"])
    assert changes.dropped == ()
    assert character.label == "Mira"
    assert character.aliases[0] == world().entity(HANDLES["e1"]).label
    assert character.profile.name_settled
