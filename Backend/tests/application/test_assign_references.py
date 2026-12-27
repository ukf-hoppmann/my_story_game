from __future__ import annotations

from itertools import count

from story_game.application.diagnostics import DropCause, ProposalOrigin
from story_game.application.llm import CandidateEntity, TurnChangeCandidate
from story_game.application.world_approval.approval_data import (
    ApproveWorldChangesRequest,
)
from story_game.application.world_approval.assign_references import AssignReferences
from story_game.application.world_approval.redirect_duplicate_entities import (
    RedirectDuplicateEntities,
)
from story_game.domain import EntityKind, WorldEntity, WorldState
from tests.ids import sid

HALL = WorldEntity(id=sid("hall"), kind=EntityKind.LOCATION, label="Halle")


def _assign(*entities: CandidateEntity):
    numbers = count(1)
    return AssignReferences(
        lambda: sid(f"id-{next(numbers)}"),
        None,
        None,
        None,
        RedirectDuplicateEntities(),
        None,
        None,
        None,
        None,
        None,
    ).apply(
        ApproveWorldChangesRequest(
            WorldState(entities=(HALL,)),
            TurnChangeCandidate(new_entities=entities),
            ProposalOrigin.TURN,
            entity_handles={"e1": HALL.id},
        )
    ).data


def _place(ref, label):
    return CandidateEntity(ref, EntityKind.LOCATION, label)


def test_new_entities_get_ids_and_duplicates_point_at_the_existing_one() -> None:
    assigned = _assign(_place("n1", "Turm"), _place("n2", "Halle"))

    assert assigned.references.entities["n1"] == sid("id-1")
    assert assigned.references.entities["n2"] == HALL.id
    assert assigned.merged == {HALL.id}
    assert assigned.drops["new_entities", 1].cause is DropCause.DUPLICATE_NAME


def test_a_local_reference_that_shadows_a_handle_is_unusable() -> None:
    assigned = _assign(_place("e1", "Turm"))

    assert "e1" not in assigned.references.entities
    assert assigned.references.poisoned == {"e1": ("new_entities", 0)}
