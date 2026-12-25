"""The rules without a model work together with the rest of the approval (TASK-102)."""

from __future__ import annotations

from itertools import count

from story_game.application.approve_initial_world import (
    ApproveInitialWorld,
    ApproveInitialWorldRequest,
)
from story_game.application.approve_world_changes import (
    ApprovedWorldChanges,
    ApproveWorldChanges,
    ApproveWorldChangesRequest,
)
from story_game.application.diagnostics import ProposalOrigin
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    TurnChangeCandidate,
    WorldInitializationCandidate,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    Condition,
    EntityKind,
    EntityLink,
    Fact,
    FactLifetime,
    InvariantCode,
    RelationKind,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

MAREN = sid("maren")
JON = sid("jon")
MILL = sid("mill")
YARD = sid("yard")
LAMP = sid("lamp")
AT_MILL = sid("at-mill")
HELD = sid("held")
HANDLES = {"e1": MAREN, "e2": JON, "e3": MILL, "e4": YARD, "e5": LAMP}
LINKS = {"l1": AT_MILL, "l2": HELD}


def world() -> WorldState:
    actor = ActorProfile(ActorRole.NEUTRAL)
    return WorldState(
        entities=(
            WorldEntity(
                MAREN,
                EntityKind.CHARACTER,
                "Maren",
                actor=actor,
                conditions=(Condition("verletzt", "am Arm"),),
            ),
            WorldEntity(JON, EntityKind.CHARACTER, "Jon", actor=actor),
            WorldEntity(MILL, EntityKind.LOCATION, "Mühle"),
            WorldEntity(YARD, EntityKind.LOCATION, "Hof"),
            WorldEntity(LAMP, EntityKind.ITEM, "Lampe"),
        ),
        links=(
            EntityLink(AT_MILL, MAREN, MILL, RelationKind.LOCATED_IN),
            EntityLink(HELD, MAREN, LAMP, RelationKind.POSSESSES),
        ),
        facts=(
            Fact(id=sid("wind"), statement="Es stürmt.", lifetime=FactLifetime.SCENE),
            Fact(id=sid("limp"), statement="Maren hinkt.", subject_id=MAREN),
        ),
        scene_location_ids=(MILL,),
    )


def approve(candidate: TurnChangeCandidate) -> tuple[ApprovedWorldChanges, WorldState]:
    numbers = count(1)
    current = world()
    changes = (
        ApproveWorldChanges(lambda: sid(f"new-{next(numbers)}"), FakeDiagnosticsLog())
        .apply(
            ApproveWorldChangesRequest(
                world=current,
                candidate=candidate,
                origin=ProposalOrigin.TURN,
                entity_handles=HANDLES,
                link_handles=LINKS,
                sequence=StorySequence(2),
            )
        )
        .data
    )
    for item in changes.operations:
        current = current.apply_operation(item.operation)
    for operation in changes.expired:
        current = current.apply_operation(operation)
    return changes, current


def test_a_whole_turn_with_every_rule_applies_to_the_state() -> None:
    changes, state = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity("hof_1", EntityKind.LOCATION, "Hof"),
                CandidateEntity("hand_1", EntityKind.ITEM, "Marens Hand"),
            ),
            entity_updates=(
                CandidateEntityUpdate("e1", added_conditions=(CandidateCondition("Verletzt"),)),
            ),
            removed_links=(CandidateRemoval("l1"), CandidateRemoval("l2")),
            added_links=(
                CandidateLink("e1", "hof_1", RelationKind.LOCATED_IN),
                CandidateLink("e2", "e5", RelationKind.POSSESSES),
                CandidateLink("e1", "hand_1", RelationKind.POSSESSES),
            ),
            added_facts=(
                CandidateFact("e1 hinkt", "e1"),
                CandidateFact("Es stürmt.", lifetime=CandidateLifetime.SCENE),
                CandidateFact("Der Wind rüttelt an hand_1.", "hand_1"),
            ),
            deactivated_entities=(CandidateRemoval("e5"),),
            scene=(CandidateSceneReference("hof_1"),),
        )
    )

    codes = {(d.area, d.index): d.code for d in changes.dropped}
    assert codes[("new_entities", 1)] is InvariantCode.BODY_PART_ITEM
    assert codes[("added_facts", 0)] is InvariantCode.DUPLICATE_FACT
    assert codes[("deactivated_entities", 0)] is InvariantCode.DEACTIVATION_IN_USE
    assert set(codes) == {
        ("new_entities", 0),
        ("new_entities", 1),
        ("added_links", 2),
        ("added_facts", 0),
        ("added_facts", 2),
        ("deactivated_entities", 0),
    }
    assert {(link.source_id, link.target_id) for link in state.active_links} == {
        (MAREN, YARD),
        (JON, LAMP),
    }
    assert state.entity(MAREN).conditions == (Condition("verletzt", "am Arm"),)
    assert [fact.statement for fact in state.active_facts] == ["Maren hinkt.", "Es stürmt."]
    assert state.scene_location_ids == (YARD,)


def test_the_game_start_applies_the_first_three_rules() -> None:
    result = ApproveInitialWorld().apply(
        ApproveInitialWorldRequest(
            WorldInitializationCandidate(
                entities=(
                    CandidateEntity("char_1", EntityKind.CHARACTER, "Maren"),
                    CandidateEntity("hand_1", EntityKind.ITEM, "linke Hand"),
                    CandidateEntity("item_1", EntityKind.ITEM, "Ring (char_1)"),
                ),
                links=(
                    CandidateLink("char_1", "hand_1", RelationKind.POSSESSES),
                    CandidateLink("char_1", "item_1", RelationKind.POSSESSES),
                ),
                facts=(
                    CandidateFact("char_1 hinkt.", "char_1"),
                    CandidateFact("Maren hinkt", "char_1"),
                ),
            )
        )
    )

    world_state = result.data
    assert [entity.label for entity in world_state.entities] == ["Maren", "Ring"]
    assert len(world_state.links) == 1
    assert [fact.statement for fact in world_state.facts] == ["Maren hinkt."]
