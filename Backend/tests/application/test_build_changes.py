from __future__ import annotations

from itertools import count

from story_game.application.diagnostics import CleanCause, DropCause, ProposalOrigin
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateFact,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.application.world_approval.apply_condition_changes import (
    ApplyConditionChanges,
)
from story_game.application.world_approval.approval_data import (
    ApproveWorldChangesRequest,
)
from story_game.application.world_approval.build_changes import (
    BuildChanges,
    BuildChangesRequest,
)
from story_game.application.world_approval.build_entity_changes import (
    BuildEntityChanges,
)
from story_game.application.world_approval.fill_character_profile import (
    FillCharacterProfile,
)
from story_game.application.world_approval.redirect_duplicate_entities import (
    RedirectedEntities,
)
from story_game.application.world_approval.references import References
from story_game.domain import (
    AddFact,
    AddLink,
    CreateEntity,
    EntityKind,
    RelationKind,
    WorldState,
)
from tests.ids import sid


def _build(candidate: TurnChangeCandidate):
    numbers = count(1)
    entities = {"n1": sid("n1")}
    return BuildChanges(
        lambda: sid(f"id-{next(numbers)}"),
        BuildEntityChanges(ApplyConditionChanges(), FillCharacterProfile()),
    ).apply(
        BuildChangesRequest(
            ApproveWorldChangesRequest(WorldState(), candidate, ProposalOrigin.TURN),
            References(entities, {}, {sid("n1"): ("new_entities", 0)}),
            RedirectedEntities(entities),
            {},
        )
    ).data


def test_every_item_becomes_one_operation_that_knows_what_it_needs() -> None:
    built = _build(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity(
                    "n1",
                    EntityKind.LOCATION,
                    "Turm",
                    conditions=(
                        CandidateCondition("alt"),
                        CandidateCondition("still", CandidateLifetime.MOMENTARY),
                    ),
                ),
            ),
            added_facts=(CandidateFact("Er ist hoch.", "n1"),),
        )
    )

    entity, fact = built.items
    assert isinstance(entity.operation, CreateEntity)
    assert [c.name for c in entity.operation.entity.conditions] == ["alt"]
    assert isinstance(fact.operation, AddFact)
    assert fact.needs == (sid("n1"),)
    assert [(c.cause, c.removed) for c in built.cleaned if c.removed] == [
        (CleanCause.MOMENTARY_CONDITION, ("still",))
    ]


def test_what_cannot_be_built_is_dropped_and_a_link_attempt_is_kept() -> None:
    built = _build(
        TurnChangeCandidate(
            added_links=(CandidateLink("n1", "n1", RelationKind.LOCATED_IN),),
            removed_links=(CandidateRemoval("l9"),),
        )
    )

    assert not [i for i in built.items if isinstance(i.operation, AddLink)]
    assert {key: drop.cause for key, drop in built.drops.items()} == {
        ("removed_links", 0): DropCause.UNKNOWN_REFERENCE,
        ("added_links", 0): DropCause.INVARIANT,
    }
    assert built.attempts == {
        ("added_links", 0): (sid("n1"), RelationKind.LOCATED_IN, sid("n1"))
    }
