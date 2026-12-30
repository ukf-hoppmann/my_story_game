"""A turn creates no entity that already exists under that name (TASK-098)."""

from __future__ import annotations

from itertools import count

import pytest

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application import Success
from story_game.application.world_approval.approve_initial_world import (
    ApproveInitialWorldRequest,
    build_approve_initial_world,
)
from story_game.application.world_approval.approve_world_changes import (
    ApprovedWorldChanges,
    ApproveWorldChangesRequest,
)
from story_game.application.diagnostics import (
    DropCause,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.llm import (
    CandidateCondition,
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
    CandidateSceneReference,
    ExtractionPart,
    TurnChangeCandidate,
)
from story_game.application.merge_extraction_parts import (
    MergeExtractionParts,
    MergeExtractionPartsRequest,
    PartCandidate,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    AddFact,
    AddLink,
    CreateEntity,
    EntityKind,
    EntityLink,
    InvariantCode,
    RelationKind,
    StorySequence,
    UpdateEntity,
    ValidationError,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid
from tests.helpers.opening_candidate import opening_candidate


BRIN = sid("brin")
OTTA = sid("otta")
MILL = sid("mill")
YARD = sid("yard")
WYRM = sid("wyrm")
GONE = sid("gone")


def actor() -> ActorProfile:
    return ActorProfile(ActorRole.NEUTRAL)


def world(*extra: WorldEntity, links: tuple[EntityLink, ...] = ()) -> WorldState:
    return WorldState(
        entities=(
            WorldEntity(
                BRIN, EntityKind.CHARACTER, "Brin", actor=actor(), aliases=("der Müller",)
            ),
            WorldEntity(OTTA, EntityKind.CHARACTER, "Otta", actor=actor()),
            WorldEntity(MILL, EntityKind.LOCATION, "Alte Mühle"),
            WorldEntity(YARD, EntityKind.LOCATION, "Hof"),
            WorldEntity(WYRM, EntityKind.CREATURE, "Sumpfwurm"),
            *extra,
        ),
        links=links,
    )


HANDLES = {"e1": BRIN, "e2": OTTA, "e3": MILL, "e4": YARD, "e5": WYRM}


def approve(
    candidate: TurnChangeCandidate,
    current: WorldState | None = None,
    diagnostics: FakeDiagnosticsLog | None = None,
    handles: dict | None = None,
) -> ApprovedWorldChanges:
    numbers = count(1)
    current = current or world()
    result = build_approve_world_changes(
        lambda: sid(f"new-{next(numbers)}"), diagnostics or FakeDiagnosticsLog()
    ).apply(
        ApproveWorldChangesRequest(
            world=current,
            candidate=candidate,
            origin=ProposalOrigin.TURN,
            entity_handles={**HANDLES, **(handles or {})},
            sequence=StorySequence(2),
        )
    )
    applied(result.data, current)  # the approved set must fit the state
    return result.data


def applied(changes: ApprovedWorldChanges, current: WorldState) -> WorldState:
    for item in changes.operations:
        current = current.apply_operation(item.operation)
    return current


def operations_of(changes: ApprovedWorldChanges, kind: type) -> list:
    return [item.operation for item in changes.operations if isinstance(item.operation, kind)]


def created(changes: ApprovedWorldChanges) -> list[WorldEntity]:
    return [operation.entity for operation in operations_of(changes, CreateEntity)]


def redirected(changes: ApprovedWorldChanges) -> list[tuple[str, int]]:
    return [
        (item.area, item.index)
        for item in changes.dropped
        if item.cause is DropCause.DUPLICATE_NAME
    ]


def new(ref: str, kind: EntityKind, label: str, **fields) -> CandidateEntity:
    return CandidateEntity(ref, kind, label, **fields)


@pytest.mark.parametrize(
    "item",
    [
        new("a", EntityKind.CHARACTER, "Brin"),
        new("a", EntityKind.LOCATION, "Alte Mühle"),
        new("a", EntityKind.CREATURE, "Brin"),
        new("a", EntityKind.CHARACTER, "Sumpfwurm"),
        new("a", EntityKind.CHARACTER, "Der Müller"),
        new("a", EntityKind.CHARACTER, "Jemand", aliases=("brin",)),
        new("a", EntityKind.LOCATION, "  alte mühle "),
        new("a", EntityKind.CHARACTER, "Brin (Hand)"),
    ],
)
def test_an_entity_that_already_exists_under_that_name_is_not_created(item) -> None:
    changes = approve(TurnChangeCandidate(new_entities=(item,)))

    assert created(changes) == []
    assert redirected(changes) == [("new_entities", 0)]


@pytest.mark.parametrize(
    "item",
    [
        new("a", EntityKind.LOCATION, "Brin"),
        new("a", EntityKind.ITEM, "Alte Mühle"),
        new("a", EntityKind.LOCATION, "Hof (hinten)"),
        new("a", EntityKind.CHARACTER, "Brinna"),
    ],
)
def test_another_kind_or_name_is_still_created(item) -> None:
    changes = approve(TurnChangeCandidate(new_entities=(item,)))

    assert len(created(changes)) == 1
    assert changes.dropped == ()


def test_an_inactive_entity_of_the_same_name_does_not_block() -> None:
    old = WorldEntity(GONE, EntityKind.ITEM, "Kienspan", inactive_at=StorySequence(1))

    changes = approve(
        TurnChangeCandidate(new_entities=(new("a", EntityKind.ITEM, "Kienspan"),)),
        world(old),
    )

    assert [entity.label for entity in created(changes)] == ["Kienspan"]


def test_links_facts_and_scene_of_the_duplicate_point_at_the_existing_one() -> None:
    current = world()
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("müller", EntityKind.CHARACTER, "Brin"),
                new("mühle", EntityKind.LOCATION, "Alte Mühle"),
            ),
            added_links=(CandidateLink("müller", "mühle", RelationKind.LOCATED_IN),),
            added_facts=(CandidateFact("Er humpelt.", "müller"),),
            scene=(CandidateSceneReference("mühle"),),
        ),
        current,
    )

    [link] = [operation.link for operation in operations_of(changes, AddLink)]
    [fact] = [operation.fact for operation in operations_of(changes, AddFact)]
    assert (link.source_id, link.target_id) == (BRIN, MILL)
    assert fact.subject_id == BRIN
    assert applied(changes, current).scene_location_ids == (MILL,)


def test_two_new_entities_of_the_same_name_become_one() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "Senna"),
                new("b", EntityKind.CHARACTER, "senna"),
            ),
            added_facts=(CandidateFact("Sie friert.", "b"),),
        )
    )

    [senna] = created(changes)
    facts = [operation.fact for operation in operations_of(changes, AddFact)]
    assert [fact.subject_id for fact in facts] == [senna.id]
    assert redirected(changes) == [("new_entities", 1)]


def test_what_refers_to_a_redirected_duplicate_falls_with_a_failing_first_one() -> None:
    class Refusing(WorldState):
        def add_entity(self, entity):
            raise ValidationError("nein", code=InvariantCode.DUPLICATE_ID)

    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "Senna"),
                new("b", EntityKind.CHARACTER, "Senna"),
            ),
            added_facts=(CandidateFact("Sie friert.", "b"),),
        ),
        Refusing(entities=world().entities),
    )

    assert changes.operations == ()
    assert [(d.area, d.cause) for d in changes.dropped] == [
        ("new_entities", DropCause.INVARIANT),
        ("new_entities", DropCause.DUPLICATE_NAME),
        ("added_facts", DropCause.DEPENDENCY),
    ]


def test_the_log_names_cause_area_and_position_but_no_name() -> None:
    diagnostics = FakeDiagnosticsLog()

    approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "Senna"),
                new("b", EntityKind.CHARACTER, "Senna"),
                new("c", EntityKind.LOCATION, "Alte Mühle"),
            )
        ),
        diagnostics=diagnostics,
    )

    events = [e for e in diagnostics.recorded if isinstance(e, ProposalItemDropped)]
    assert [(e.area, e.index, e.cause, e.code, e.entity_kind, e.dependency) for e in events] == [
        ("new_entities", 1, DropCause.DUPLICATE_NAME, None, EntityKind.CHARACTER,
         ("new_entities", 0)),
        ("new_entities", 2, DropCause.DUPLICATE_NAME, None, EntityKind.LOCATION, None),
    ]
    fields = " ".join(str(dict(e.log_fields())) for e in events)
    assert "duplicate_name" in fields
    assert "Senna" not in fields and "Mühle" not in fields


HATCHET = sid("hatchet")


def owned_hatchet(owner=BRIN) -> WorldState:
    links = () if owner is None else (
        EntityLink(sid("l-hatchet"), owner, HATCHET, RelationKind.POSSESSES),
    )
    return world(WorldEntity(HATCHET, EntityKind.ITEM, "Beil"), links=links)


def new_hatchet(owner_ref: str | None, *more: CandidateEntity) -> TurnChangeCandidate:
    return TurnChangeCandidate(
        new_entities=(new("beil", EntityKind.ITEM, "Beil"), *more),
        added_links=(
            () if owner_ref is None
            else (CandidateLink(owner_ref, "beil", RelationKind.POSSESSES),)
        ),
    )


@pytest.mark.parametrize(
    ("existing_owner", "given_owner"),
    [(None, None), (None, "e2"), (BRIN, None), (BRIN, "e1")],
)
def test_an_item_without_another_owner_is_redirected(existing_owner, given_owner) -> None:
    changes = approve(new_hatchet(given_owner), owned_hatchet(existing_owner))

    assert created(changes) == []
    assert redirected(changes) == [("new_entities", 0)]


def test_an_item_given_to_someone_else_is_another_one() -> None:
    changes = approve(new_hatchet("e2"), owned_hatchet(BRIN))

    [second] = created(changes)
    assert second.label == "Beil"
    [link] = [operation.link for operation in operations_of(changes, AddLink)]
    assert (link.source_id, link.target_id) == (OTTA, second.id)


def test_the_new_owner_is_compared_after_their_own_redirect() -> None:
    changes = approve(
        new_hatchet("müller", new("müller", EntityKind.CHARACTER, "der Müller")),
        owned_hatchet(BRIN),
    )

    assert created(changes) == []
    assert redirected(changes) == [("new_entities", 0), ("new_entities", 1)]


def test_an_item_prefers_the_same_named_one_its_owner_already_has() -> None:
    second = sid("hatchet-2")
    current = world(
        WorldEntity(HATCHET, EntityKind.ITEM, "Beil"),
        WorldEntity(second, EntityKind.ITEM, "Beil"),
        links=(
            EntityLink(sid("l1"), BRIN, HATCHET, RelationKind.POSSESSES),
            EntityLink(sid("l2"), OTTA, second, RelationKind.POSSESSES),
        ),
    )

    changes = approve(
        TurnChangeCandidate(
            new_entities=(new("beil", EntityKind.ITEM, "Beil"),),
            added_facts=(CandidateFact("Die Klinge ist stumpf.", "beil"),),
            added_links=(CandidateLink("e2", "beil", RelationKind.POSSESSES),),
        ),
        current,
    )

    assert created(changes) == []
    [fact] = [operation.fact for operation in operations_of(changes, AddFact)]
    assert fact.subject_id == second


@pytest.mark.parametrize(
    ("second_owner", "expected"),
    [("e1", ["Zunder"]), (None, ["Zunder"]), ("e2", ["Zunder", "Zunder"])],
)
def test_two_new_items_compare_the_owners_the_proposal_gives_them(second_owner, expected) -> None:
    links = [CandidateLink("e1", "a", RelationKind.POSSESSES)]
    if second_owner:
        links.append(CandidateLink(second_owner, "b", RelationKind.POSSESSES))
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.ITEM, "Zunder"),
                new("b", EntityKind.ITEM, "Zunder"),
            ),
            added_links=tuple(links),
        )
    )

    assert [entity.label for entity in created(changes)] == expected


def test_an_addition_in_parentheses_counts_for_an_item() -> None:
    changes = approve(
        TurnChangeCandidate(new_entities=(new("a", EntityKind.ITEM, "Beil (rostig)"),)),
        owned_hatchet(None),
    )

    assert len(created(changes)) == 1


def aliases_of(changes: ApprovedWorldChanges, entity_id, current: WorldState | None = None):
    return applied(changes, current or world()).entity(entity_id).aliases


def test_the_other_names_of_a_duplicate_become_aliases_first() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "der Müller",
                    description="neu", aliases=("Brin (Hand)", "Meister Brin")),
            ),
            added_facts=(CandidateFact("Er humpelt.", "a"),),
        )
    )

    first = changes.operations[0].operation
    assert isinstance(first, UpdateEntity)
    assert first.entity.id == BRIN
    assert first.entity.aliases == ("der Müller", "Meister Brin")
    assert first.entity.description == ""
    assert aliases_of(changes, BRIN) == ("der Müller", "Meister Brin")


def test_a_duplicate_without_new_names_adds_no_update() -> None:
    changes = approve(
        TurnChangeCandidate(new_entities=(new("a", EntityKind.CHARACTER, "brin"),))
    )

    assert changes.operations == ()


def test_an_empty_alias_list_in_an_update_removes_nothing() -> None:
    changes = approve(
        TurnChangeCandidate(
            entity_updates=(CandidateEntityUpdate(
                "e1", (CandidateCondition("müde"),), aliases=()
            ),)
        )
    )

    assert aliases_of(changes, BRIN) == ("der Müller",)
    assert [c.name for c in applied(changes, world()).entity(BRIN).conditions] == ["müde"]


def test_several_updates_and_a_redirect_lose_no_alias() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "Brin", aliases=("Meister Brin",)),
            ),
            entity_updates=(
                CandidateEntityUpdate("e1", aliases=("Alter", "BRIN", "der müller")),
                CandidateEntityUpdate("e1", (CandidateCondition("müde"),)),
                CandidateEntityUpdate("e1", aliases=("alter", "Brummbär")),
            ),
        )
    )

    expected = ("der Müller", "Alter", "Brummbär", "Meister Brin")
    updates = operations_of(changes, UpdateEntity)
    # The redirect adds all aliases; only the new condition is left to update.
    assert [update.entity.aliases for update in updates] == [expected] * 2
    assert aliases_of(changes, BRIN) == expected


def test_the_alias_of_a_redirect_survives_a_dropped_update() -> None:
    class Refusing(WorldState):
        def update_entity(self, entity):
            if any(c.name == "abgelehnt" for c in entity.conditions):
                raise ValidationError("nein", code=InvariantCode.ENTITY_KIND_CHANGE)
            return WorldState.update_entity(self, entity)

    current = Refusing(entities=world().entities)
    changes = approve(
        TurnChangeCandidate(
            new_entities=(new("a", EntityKind.CHARACTER, "Brin", aliases=("Alter",)),),
            entity_updates=(CandidateEntityUpdate("e1", (CandidateCondition("abgelehnt"),)),),
        ),
        current,
    )

    assert [d.area for d in changes.dropped] == ["new_entities", "entity_updates"]
    assert aliases_of(changes, BRIN, current) == ("der Müller", "Alter")


def test_the_first_of_two_new_entities_gets_the_names_of_the_second() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "Senna", aliases=("Heilerin",)),
                new("b", EntityKind.CHARACTER, "Heilerin", aliases=("Frau Senna",)),
            )
        )
    )

    [senna] = created(changes)
    assert senna.aliases == ("Heilerin", "Frau Senna")
    assert operations_of(changes, UpdateEntity) == []


def test_a_new_entity_is_matched_by_a_name_a_redirect_added() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "Brin", aliases=("Meister Brin",)),
                new("b", EntityKind.CHARACTER, "Meister Brin"),
            )
        )
    )

    assert created(changes) == []


def test_the_initial_world_holds_a_twice_proposed_character_once() -> None:
    world_at_start = build_approve_initial_world().apply(
        ApproveInitialWorldRequest(
            opening_candidate(
                entities=(
                    new("a", EntityKind.CHARACTER, "Senna"),
                    new("b", EntityKind.CHARACTER, "Senna", aliases=("Heilerin",)),
                ),
                facts=(CandidateFact("Sie friert.", "b"),),
            )
        )
    )

    assert isinstance(world_at_start, Success)
    [senna] = world_at_start.data.entities
    assert senna.aliases == ("Heilerin",)
    assert world_at_start.data.facts[0].subject_id == senna.id


@pytest.mark.parametrize(
    ("ref", "kind", "label", "link"),
    [
        ("müller", EntityKind.CHARACTER, "Brin", ("e1", "e3", RelationKind.LOCATED_IN)),
        ("beil", EntityKind.ITEM, "Beil", ("e1", "e6", RelationKind.POSSESSES)),
    ],
)
def test_a_link_stated_for_both_of_a_pair_stays_once(ref, kind, label, link) -> None:
    source, target, relation = link
    twin = (
        (ref, target, relation) if kind is EntityKind.CHARACTER
        else (source, ref, relation)
    )
    current = owned_hatchet(None)

    changes = approve(
        TurnChangeCandidate(
            new_entities=(new(ref, kind, label),),
            added_links=(CandidateLink(*link), CandidateLink(*twin)),
        ),
        current,
        handles={"e6": HATCHET},
    )

    assert len(operations_of(changes, AddLink)) == 1
    assert [(d.area, d.index, d.cause) for d in changes.dropped] == [
        ("new_entities", 0, DropCause.DUPLICATE_NAME),
        ("added_links", 1, DropCause.DUPLICATE),
    ]


def test_the_same_place_twice_in_the_scene_keeps_the_scene() -> None:
    current = world()
    changes = approve(
        TurnChangeCandidate(
            new_entities=(new("mühle", EntityKind.LOCATION, "Alte Mühle"),),
            scene=(
                CandidateSceneReference("e3"),
                CandidateSceneReference("mühle"),
                CandidateSceneReference("e4"),
            ),
        ),
        current,
    )

    assert applied(changes, current).scene_location_ids == (MILL, YARD)


# ------------------------------------------------------------- same_as (TASK-100)


def marked(changes: ApprovedWorldChanges) -> list[tuple[str, int]]:
    return [
        (item.area, item.index)
        for item in changes.dropped
        if item.cause is DropCause.SAME_AS
    ]


@pytest.mark.parametrize(
    ("kind", "handle", "existing"),
    [
        (EntityKind.CHARACTER, "e1", BRIN),
        (EntityKind.LOCATION, "e3", MILL),
        (EntityKind.CREATURE, "e1", BRIN),
        (EntityKind.CHARACTER, "e5", WYRM),
    ],
)
def test_the_handle_of_same_as_redirects_an_entity_of_another_name(kind, handle, existing) -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(new("a", kind, "Der Unbekannte", same_as=handle),),
            added_facts=(CandidateFact("Es ist spät.", "a"),),
        )
    )

    assert created(changes) == []
    assert marked(changes) == [("new_entities", 0)]
    assert redirected(changes) == []
    [fact] = [operation.fact for operation in operations_of(changes, AddFact)]
    assert fact.subject_id == existing
    assert "Der Unbekannte" in aliases_of(changes, existing)


@pytest.mark.parametrize(
    ("kind", "same_as"),
    [
        (EntityKind.CHARACTER, None),
        (EntityKind.CHARACTER, ""),
        (EntityKind.CHARACTER, "e99"),
        (EntityKind.CHARACTER, "l1"),
        (EntityKind.CHARACTER, "other"),
        (EntityKind.CHARACTER, "Brin"),
        (EntityKind.LOCATION, "e1"),
        (EntityKind.ITEM, "e3"),
    ],
)
def test_an_invalid_same_as_drops_nothing(kind, same_as) -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("other", EntityKind.FACTION, "Die Zunft"),
                new("a", kind, "Der Unbekannte", same_as=same_as),
            )
        )
    )

    assert [entity.label for entity in created(changes)] == ["Die Zunft", "Der Unbekannte"]
    assert changes.dropped == ()


def test_same_as_does_not_point_at_an_inactive_entity() -> None:
    old = WorldEntity(GONE, EntityKind.ITEM, "Kienspan", inactive_at=StorySequence(1))

    changes = approve(
        TurnChangeCandidate(new_entities=(new("a", EntityKind.ITEM, "Span", same_as="e6"),)),
        world(old),
        handles={"e6": GONE},
    )

    assert [entity.label for entity in created(changes)] == ["Span"]


def test_the_name_wins_over_same_as() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(new("a", EntityKind.CHARACTER, "Otta", same_as="e1"),),
            added_facts=(CandidateFact("Sie friert.", "a"),),
        )
    )

    [fact] = [operation.fact for operation in operations_of(changes, AddFact)]
    assert fact.subject_id == OTTA
    assert redirected(changes) == [("new_entities", 0)]
    assert marked(changes) == []


def test_an_item_given_to_someone_else_is_redirected_by_same_as_only() -> None:
    candidate = TurnChangeCandidate(
        new_entities=(new("beil", EntityKind.ITEM, "Beil", same_as="e6"),),
        added_links=(CandidateLink("e2", "beil", RelationKind.POSSESSES),),
    )

    changes = approve(candidate, owned_hatchet(BRIN), handles={"e6": HATCHET})

    assert created(changes) == []
    assert marked(changes) == [("new_entities", 0)]
    # The new owner replaces the old one (STORY-024).
    assert [d.area for d in changes.dropped] == ["new_entities"]
    assert [o.link.source_id for o in operations_of(changes, AddLink)] != [BRIN]


def test_a_later_new_entity_is_matched_by_the_name_same_as_added() -> None:
    changes = approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "Der Unbekannte", same_as="e1"),
                new("b", EntityKind.CHARACTER, "Der Unbekannte"),
            )
        )
    )

    assert created(changes) == []
    assert marked(changes) == [("new_entities", 0)]
    assert redirected(changes) == [("new_entities", 1)]


def test_a_split_extraction_naming_the_new_entity_reaches_the_existing_one() -> None:
    entities = TurnChangeCandidate(
        new_entities=(new("a", EntityKind.CHARACTER, "Der Unbekannte", same_as="e1"),)
    )
    others = TurnChangeCandidate(
        added_links=(CandidateLink("Der Unbekannte", "e3", RelationKind.LOCATED_IN),),
        added_facts=(CandidateFact("Er humpelt.", "Der Unbekannte"),),
    )
    merged = MergeExtractionParts().apply(
        MergeExtractionPartsRequest(
            (
                PartCandidate((ExtractionPart.ENTITIES,), entities),
                PartCandidate((ExtractionPart.RELATIONS, ExtractionPart.FACTS), others),
            ),
            frozenset(HANDLES),
        )
    ).data

    changes = approve(merged)

    [link] = [operation.link for operation in operations_of(changes, AddLink)]
    [fact] = [operation.fact for operation in operations_of(changes, AddFact)]
    assert (link.source_id, fact.subject_id) == (BRIN, BRIN)


def test_the_log_tells_both_reasons_apart_without_a_name() -> None:
    diagnostics = FakeDiagnosticsLog()

    approve(
        TurnChangeCandidate(
            new_entities=(
                new("a", EntityKind.CHARACTER, "Otta"),
                new("b", EntityKind.CHARACTER, "Der Unbekannte", same_as="e1"),
            )
        ),
        diagnostics=diagnostics,
    )

    events = [e for e in diagnostics.recorded if isinstance(e, ProposalItemDropped)]
    assert [(e.index, e.cause, e.code, e.dependency) for e in events] == [
        (0, DropCause.DUPLICATE_NAME, None, None),
        (1, DropCause.SAME_AS, None, None),
    ]
    fields = " ".join(str(dict(e.log_fields())) for e in events)
    assert "same_as" in fields and "Unbekannte" not in fields


def test_what_a_redirect_adds_comes_with_the_new_name_in_one_operation() -> None:
    """The aliases then hold the old label, which must not still be the label."""
    result = approve(
        TurnChangeCandidate(
            new_entities=(new("n1", EntityKind.CHARACTER, "Ottilie"),),
            entity_updates=(CandidateEntityUpdate("e2", new_name="Ottilie"),),
        )
    )

    (operation,) = (item.operation for item in result.operations)
    assert (operation.entity.label, operation.entity.aliases) == ("Ottilie", ("Otta",))
