"""Approval of the initial extraction at game start, item by item."""

from __future__ import annotations

from itertools import count

import pytest

from story_game.application import Success
from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.diagnostics import (
    DropCause,
    ProposalApproved,
    ProposalItemDropped,
    ProposalOrigin,
    ProposalPartiallyApproved,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateRemoval,
    CandidateSceneReference,
    CandidateFact,
    CandidateKnowledge,
    CandidateLink,
    TurnChangeCandidate,
)
from story_game.domain import (
    ActorRole,
    EntityKind,
    InvariantCode,
    RelationKind,
    Visibility,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid
from tests.helpers.opening_candidate import opening_candidate


def approve(candidate: TurnChangeCandidate, diagnostics=None):
    numbers = count(1)
    diagnostics = diagnostics or FakeDiagnosticsLog()
    result = build_approve_initial_world(
        lambda: sid(f"id-{next(numbers)}"), diagnostics
    ).apply(ApproveInitialWorldRequest(candidate))
    assert isinstance(result, Success)
    return result.data, diagnostics


def character(ref: str, label: str | None = None) -> CandidateEntity:
    return CandidateEntity(ref, EntityKind.CHARACTER, label or ref)


def location(ref: str, label: str | None = None) -> CandidateEntity:
    return CandidateEntity(ref, EntityKind.LOCATION, label or ref)


def item(ref: str, label: str | None = None) -> CandidateEntity:
    return CandidateEntity(ref, EntityKind.ITEM, label or ref)


def dropped(diagnostics) -> list[ProposalItemDropped]:
    return [e for e in diagnostics.recorded if isinstance(e, ProposalItemDropped)]


def labels(world) -> list[str]:
    return [entity.label for entity in world.entities]


def test_of_two_owners_of_one_item_the_last_counts() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(
                character("Eva"),
                character("Lora"),
                character("Narrator"),
                location("Wohnzimmer"),
                location("Couch"),
                item("Stoffgewebe"),
            ),
            links=(
                CandidateLink("Eva", "Couch", RelationKind.LOCATED_IN),
                CandidateLink("Lora", "Couch", RelationKind.LOCATED_IN),
                CandidateLink("Narrator", "Wohnzimmer", RelationKind.LOCATED_IN),
                CandidateLink(
                    "Eva", "Stoffgewebe", RelationKind.POSSESSES, 1,
                    "Eva trägt das Stoffgewebe.",
                ),
                CandidateLink(
                    "Lora", "Stoffgewebe", RelationKind.POSSESSES, 1,
                    "Lora trägt das Stoffgewebe.",
                ),
            ),
            facts=(
                CandidateFact(
                    "Die Luft im Wohnzimmer ist kühl und staubig nach dem Nachmittag.",
                    "Wohnzimmer",
                ),
                CandidateFact(
                    "Eva und Lora sitzen dicht nebeneinander auf der Couch.", "Eva"
                ),
            ),
            scene_refs=("Wohnzimmer",),
        )
    )

    assert labels(world) == [
        "Eva", "Lora", "Narrator", "Wohnzimmer", "Couch", "Stoffgewebe",
    ]
    assert [link.kind for link in world.links] == [
        *[RelationKind.LOCATED_IN] * 3, RelationKind.POSSESSES,
    ]
    assert world.links[-1].source_id == world.entities[1].id
    assert len(world.facts) == 2
    assert world.scene_location_ids == (world.entities[3].id,)
    events = dropped(diagnostics)
    assert [(e.area, e.index, e.cause, e.code, e.proposal) for e in events] == [
        (
            "added_links", 3, DropCause.SUPERSEDED, None, ProposalOrigin.INITIAL_WORLD,
        ),
    ]
    (summary,) = [
        e for e in diagnostics.recorded if isinstance(e, ProposalPartiallyApproved)
    ]
    assert (summary.proposal, summary.approved, summary.dropped) == (
        ProposalOrigin.INITIAL_WORLD, 13, 1,
    )


def test_every_character_gets_the_neutral_role_and_other_kinds_none() -> None:
    world, _ = approve(
        opening_candidate(
            entities=(character("maren"), location("dungeon"), item("lampe")),
            links=(CandidateLink("maren", "lampe", RelationKind.POSSESSES, 1),),
        )
    )

    maren, dungeon, lampe = world.entities
    assert maren.actor is not None and maren.actor.role is ActorRole.NEUTRAL
    assert dungeon.actor is None and lampe.actor is None
    assert len(world.links) == 1
    assert world.knowledge == () and world.rules == () and world.goals == ()


def test_references_match_regardless_of_case_and_surrounding_whitespace() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character(" Maren "), location("Dungeon")),
            links=(CandidateLink("MAREN", "dungeon ", RelationKind.LOCATED_IN),),
            facts=(CandidateFact("Maren friert.", "maren"),),
            scene_refs=(" DUNGEON",),
        )
    )

    assert len(world.links) == 1 and len(world.facts) == 1
    assert world.facts[0].subject_id == world.entities[0].id
    assert world.scene_location_ids == (world.entities[1].id,)
    assert dropped(diagnostics) == []


def test_exact_duplicate_links_are_merged_and_do_not_drop_each_other() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character("eva"), item("tuch")),
            links=(
                CandidateLink("eva", "tuch", RelationKind.POSSESSES, 1, "trägt es"),
                CandidateLink("EVA", " tuch", RelationKind.POSSESSES, 1, "trägt es"),
            ),
        )
    )

    assert len(world.links) == 1
    assert dropped(diagnostics) == []


def test_a_duplicate_local_reference_drops_its_entities_and_dependents() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(
                character("eva"),
                location("raum"),
                location("RAUM", "Anderer Raum"),
            ),
            links=(
                CandidateLink("eva", "raum", RelationKind.LOCATED_IN),
            ),
            facts=(CandidateFact("Es ist kalt.", "raum"),),
            scene_refs=("raum",),
        )
    )

    assert labels(world) == ["eva"]
    assert world.links == () and world.facts == ()
    assert world.scene_location_ids == ()
    causes = {(e.area, e.cause) for e in dropped(diagnostics)}
    assert ("new_entities", DropCause.INVARIANT) in causes
    assert ("added_links", DropCause.DEPENDENCY) in causes
    assert ("added_facts", DropCause.DEPENDENCY) in causes
    assert ("scene", DropCause.DEPENDENCY) in causes


def test_an_unknown_reference_drops_only_the_item_naming_it() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character("eva"), location("raum")),
            links=(
                CandidateLink("eva", "raum", RelationKind.LOCATED_IN),
                CandidateLink("eva", "keller", RelationKind.LOCATED_IN),
            ),
            facts=(CandidateFact("Eva friert.", "eva"), CandidateFact("X.", "niemand")),
        )
    )

    assert len(world.links) == 1 and len(world.facts) == 1
    assert [(e.area, e.index, e.cause) for e in dropped(diagnostics)] == [
        ("added_links", 1, DropCause.UNKNOWN_REFERENCE),
        ("added_facts", 1, DropCause.UNKNOWN_REFERENCE),
    ]


def test_an_unknown_scene_location_is_dropped_and_the_rest_kept() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(location("raum"),),
            scene_refs=("keller", "raum"),
        )
    )

    assert world.scene_location_ids == (world.entities[0].id,)
    assert [(e.area, e.index) for e in dropped(diagnostics)] == [("scene", 0)]


def test_a_scene_on_a_non_location_is_dropped() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character("eva"), location("raum")),
            scene_refs=("eva", "raum"),
        )
    )

    assert world.scene_location_ids == (world.entities[1].id,)
    (event,) = dropped(diagnostics)
    assert (event.area, event.index, event.cause) == (
        "scene", 0, DropCause.INVARIANT,
    )


def test_a_link_violating_a_domain_invariant_is_dropped_alone() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character("eva"), item("tuch"), location("raum")),
            links=(
                CandidateLink("tuch", "eva", RelationKind.POSSESSES, 1),
                CandidateLink("eva", "raum", RelationKind.LOCATED_IN),
            ),
        )
    )

    assert [link.kind for link in world.links] == [RelationKind.LOCATED_IN]
    (event,) = dropped(diagnostics)
    assert (event.area, event.index, event.cause) == (
        "added_links", 0, DropCause.INVARIANT,
    )
    assert event.code is InvariantCode.POSSESSES_SOURCE_NOT_ACTOR


def test_two_places_for_one_entity_contradict_and_both_are_dropped() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character("eva"), location("a"), location("b")),
            links=(
                CandidateLink("eva", "a", RelationKind.LOCATED_IN),
                CandidateLink("eva", "b", RelationKind.LOCATED_IN),
            ),
        )
    )

    assert world.links == ()
    assert {e.cause for e in dropped(diagnostics)} == {DropCause.CONFLICT}


def test_an_empty_candidate_yields_an_empty_world_and_only_the_counts() -> None:
    world, diagnostics = approve(opening_candidate())

    assert world.entities == () and world.links == () and world.facts == ()
    assert world.scene_location_ids == ()
    assert diagnostics.recorded == [
        ProposalApproved(proposal=ProposalOrigin.INITIAL_WORLD, approved=0, dropped=0)
    ]


def test_an_almost_entirely_invalid_candidate_still_yields_a_world() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character("eva"),),
            links=(CandidateLink("eva", "weg_1", RelationKind.LOCATED_IN),),
            facts=(CandidateFact("Nichts.", "weg_1"),),
            scene_refs=("weg_1",),
        )
    )

    assert labels(world) == ["eva"]
    assert len(dropped(diagnostics)) == 3


def test_a_self_referencing_link_is_dropped_without_an_exception() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character("maren"),),
            links=(CandidateLink("maren", "maren", RelationKind.KNOWS),),
        )
    )

    assert labels(world) == ["maren"] and world.links == ()
    (event,) = dropped(diagnostics)
    assert (event.area, event.cause) == ("added_links", DropCause.INVARIANT)


def test_a_reference_that_looks_like_the_old_reserved_word_is_ordinary() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(character("player_character", "Alma"),)
        )
    )

    assert labels(world) == ["Alma"]
    assert world.entities[0].actor.role is ActorRole.NEUTRAL
    assert dropped(diagnostics) == []


def test_an_alias_matching_a_seed_name_is_not_policed() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(
                CandidateEntity("alma", EntityKind.CHARACTER, "Alma", aliases=("maren",)),
            )
        )
    )

    assert labels(world) == ["Alma"] and dropped(diagnostics) == []


def test_a_duplicated_scene_reference_is_dropped_and_other_items_stay() -> None:
    world, diagnostics = approve(
        opening_candidate(
            entities=(location("dungeon"), character("eva")),
            links=(CandidateLink("eva", "dungeon", RelationKind.LOCATED_IN),),
            scene_refs=("dungeon", "Dungeon"),
        )
    )

    assert len(world.links) == 1
    assert world.scene_location_ids == ()
    assert {(e.area, e.cause) for e in dropped(diagnostics)} == {
        ("scene", DropCause.INVARIANT)
    }


def test_only_new_entities_links_facts_and_the_scene_are_used() -> None:
    """The opening is compared with nothing, so there is nothing to change."""
    world, diagnostics = approve(
        TurnChangeCandidate(
            new_entities=(character("Eva"), location("Halle")),
            added_links=(CandidateLink("Eva", "Halle", RelationKind.LOCATED_IN),),
            added_facts=(CandidateFact("Eva schuldet Geld.", "Eva"),),
            scene=(CandidateSceneReference("Halle"),),
            entity_updates=(CandidateEntityUpdate("e1", aliases=("Ev",)),),
            removed_links=(CandidateRemoval("l1"),),
            removed_facts=(CandidateRemoval("f1"),),
            deactivated_entities=(CandidateRemoval("e2"),),
        )
    )

    assert labels(world) == ["Eva", "Halle"]
    assert len(world.links) == 1 and len(world.facts) == 1
    assert dropped(diagnostics) == []


def test_the_opening_takes_over_knowers_and_secrets_from_turn_one() -> None:
    world, _ = approve(
        TurnChangeCandidate(
            new_entities=(character("N1", "Jonas"),),
            added_facts=(CandidateFact("Er ist der Erbe.", "n1", secret=True),),
            knowledge=(CandidateKnowledge(" N1 ", added_fact=0),),
        )
    )

    (jonas,) = world.entities
    (fact,) = world.facts
    assert [(e.actor_id, e.fact_id, e.learned_at.value) for e in world.knowledge] == [
        (jonas.id, fact.id, 1)
    ]
    assert fact.visibility == Visibility.actor_known(jonas.id)


def test_the_opening_takes_over_no_forgetting() -> None:
    world, diagnostics = approve(
        TurnChangeCandidate(
            new_entities=(character("n1", "Jonas"),),
            added_facts=(CandidateFact("Er ist der Erbe.", "n1", secret=True),),
            knowledge=(CandidateKnowledge("n1", added_fact=0),),
            forgotten_knowledge=(CandidateKnowledge("n1", added_fact=0),),
        )
    )

    (entry,) = world.knowledge
    assert entry.forgotten_at is None
    assert dropped(diagnostics) == []
