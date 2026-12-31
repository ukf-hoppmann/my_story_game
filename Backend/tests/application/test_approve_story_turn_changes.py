from __future__ import annotations

from dataclasses import replace

import pytest

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application import Success
from story_game.application.world_approval.approve_story_turn_changes import (
    ApproveStoryTurnChangesRequest,
    build_approve_story_turn_changes,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChangesRequest,
)
from story_game.application.extract_story_turn_changes import ExtractedTurnChanges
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
)
from story_game.application.select_extraction_excerpt import (
    ExtractionExcerptLimits,
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
)
from story_game.application.story_prompt_sections import extraction_projection
from story_game.application.story_turn_context import (
    SelectStoryTurnContextRequest,
    build_story_turn_context_selection,
)
from story_game.application.diagnostics import (
    ProposalApproved,
    DropCause,
    ProposalItemDropped,
    ProposalOrigin,
    ProposalPartiallyApproved,
    RefShape,
    ref_shape,
)
from story_game.domain import (
    ActorRole,
    AddFact,
    AddLink,
    CreateEntity,
    DeactivateEntity,
    InactiveReason,
    DeactivateFact,
    EntityKind,
    Fact,
    FactLifetime,
    InvariantCode,
    RelationKind,
    RemoveFact,
    RemoveLink,
    SetSceneLocations,
    StateRevision,
    StorySequence,
    UpdateEntity,
    WorldEntity,
    WorldState,
)
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid


def state():
    return w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")


WIDE_NARRATION = "Du redest mit Alma, Jonas und dem Wirt in der Hauptstadt am Schwarzwald, die Öllampe."


def projection(wide: bool = False, **limits):
    result = build_extraction_excerpt_selection(ExtractionExcerptLimits(**limits)).apply(
        SelectExtractionExcerptRequest(
            state().world, (w.MAREN,), WIDE_NARRATION if wide else "Du gehst hinaus."
        )
    )
    assert isinstance(result, Success), result
    return extraction_projection(result.data)


def handle_of(entity_id, wide: bool = False) -> str:
    found = projection(wide).entity_handles
    return next(handle for handle, value in found.items() if value == entity_id)


def link_handle_of(link_id, wide: bool = False) -> str:
    found = projection(wide).link_handles
    return next(handle for handle, value in found.items() if value == link_id)


def fact_handle_of(fact_id) -> str:
    found = projection().fact_handles
    return next(handle for handle, value in found.items() if value == fact_id)


def approve(candidate: TurnChangeCandidate, diagnostics=None, wide: bool = False, shown=None):
    ids = iter(f"new-{number}" for number in range(1, 20))
    from tests.ids import sid

    return build_approve_story_turn_changes(
        lambda: sid(next(ids)), diagnostics or FakeDiagnosticsLog()
    ).apply(
        ApproveStoryTurnChangesRequest(
            state(), ExtractedTurnChanges(candidate, shown or projection(wide))
        )
    )


def without_content_id(event: ProposalItemDropped) -> ProposalItemDropped:
    """The random content id is hex and can spell a handle such as ``e1``."""
    return replace(event, content_id=None)


def operations(candidate: TurnChangeCandidate):
    result = approve(candidate)
    assert isinstance(result, Success), result
    return result.data.approved.changes


def test_an_empty_proposal_yields_an_empty_but_valid_change_set() -> None:
    result = approve(TurnChangeCandidate())

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    assert result.data.approved.base_revision == StateRevision(1)


def test_a_new_entity_becomes_a_create_operation_with_a_fresh_id() -> None:
    changes = operations(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("wald", EntityKind.LOCATION, "Moorwiese"),)
        )
    )

    assert len(changes) == 1
    assert isinstance(changes[0], CreateEntity)
    assert changes[0].entity.label == "Moorwiese"


def test_a_new_character_with_a_new_item_and_a_known_acquaintance_is_accepted() -> None:
    changes = operations(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity("haendler", EntityKind.CHARACTER, "Händler"),
                CandidateEntity("ware", EntityKind.ITEM, "Ware"),
            ),
            added_links=(
                CandidateLink("haendler", "ware", RelationKind.POSSESSES),
                CandidateLink("haendler", handle_of(w.MAREN), RelationKind.KNOWS),
            ),
        )
    )

    created = {c.entity.kind: c.entity for c in changes if isinstance(c, CreateEntity)}
    assert created[EntityKind.CHARACTER].actor is not None
    assert created[EntityKind.CHARACTER].actor.role is ActorRole.NEUTRAL
    assert created[EntityKind.ITEM].actor is None


def test_new_entities_of_other_kinds_get_no_actor() -> None:
    changes = operations(
        TurnChangeCandidate(
            new_entities=tuple(
                CandidateEntity(f"neu{index}", kind, f"Ding {index}")
                for index, kind in enumerate(
                    (
                        EntityKind.LOCATION,
                        EntityKind.ITEM,
                        EntityKind.CREATURE,
                        EntityKind.FACTION,
                    )
                )
            )
        )
    )

    created = [c for c in changes if isinstance(c, CreateEntity)]
    assert len(created) == 4
    assert all(c.entity.actor is None for c in created)
    # The new item lies at the scene (STORY-024).
    assert [type(c) for c in changes if not isinstance(c, CreateEntity)] == [AddLink]


def test_a_handle_resolves_to_the_entity_it_stood_for() -> None:
    changes = operations(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Maren friert.", handle_of(w.MAREN)),)
        )
    )

    assert isinstance(changes[0], AddFact)
    assert changes[0].fact.subject_id == w.MAREN


def test_a_move_removes_the_old_place_before_adding_the_new_one() -> None:
    """Otherwise the domain would reject two current locations at once."""
    changes = operations(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("wald", EntityKind.LOCATION, "Schwarzwald"),),
            added_links=(
                CandidateLink(handle_of(w.MAREN), "wald", RelationKind.LOCATED_IN),
            ),
            removed_links=(
                CandidateRemoval(link_handle_of(w.sid("l-maren-tavern"))),
            ),
        )
    )

    kinds = [type(change) for change in changes]
    assert kinds.index(RemoveLink) < kinds.index(AddLink)


def test_a_retired_fact_becomes_a_remove_operation() -> None:
    changes = operations(
        TurnChangeCandidate(
            removed_facts=(CandidateRemoval(fact_handle_of(w.sid("f-tavern-warm"))),)
        )
    )

    assert changes == (RemoveFact(w.sid("f-tavern-warm")),)


def test_the_new_scene_is_resolved_including_freshly_created_places() -> None:
    changes = operations(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("wald", EntityKind.LOCATION, "Schwarzwald"),),
            scene=(CandidateSceneReference("wald"),),
        )
    )

    scene = next(change for change in changes if isinstance(change, SetSceneLocations))
    assert len(scene.location_ids) == 1


def test_an_entity_update_changes_only_the_fields_it_names() -> None:
    changes = operations(
        TurnChangeCandidate(
            entity_updates=(
                CandidateEntityUpdate(
                    handle_of(w.WIRT), (CandidateCondition("durchnässt"),)
                ),
            )
        )
    )

    updated = next(change for change in changes if isinstance(change, UpdateEntity))
    assert [c.name for c in updated.entity.conditions] == ["durchnässt"]
    assert updated.entity.description == state().world.entity(w.WIRT).description
    assert updated.entity.label == "Bertram"
    assert updated.entity.aliases == ("der Wirt",)


def test_a_duplicate_local_reference_drops_both_entities_and_what_points_at_them() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity("wald", EntityKind.LOCATION, "Wald"),
                CandidateEntity("wald", EntityKind.LOCATION, "Anderer Wald"),
                CandidateEntity("see", EntityKind.LOCATION, "See"),
            ),
            added_facts=(CandidateFact("Der Wald ist dunkel.", "wald"),),
            scene=(CandidateSceneReference("wald"), CandidateSceneReference("see")),
        ),
        diagnostics,
    )

    assert isinstance(result, Success)
    kinds = [type(change) for change in result.data.approved.changes]
    assert kinds == [CreateEntity, SetSceneLocations]
    dropped = _dropped(diagnostics)
    assert [(e.area, e.index) for e in dropped] == [
        ("new_entities", 0),
        ("new_entities", 1),
        ("added_facts", 0),
        ("scene", 0),
    ]


def _dropped(diagnostics) -> list[ProposalItemDropped]:
    return [e for e in diagnostics.recorded if isinstance(e, ProposalItemDropped)]


@pytest.mark.parametrize(
    "candidate",
    [
        pytest.param(
            TurnChangeCandidate(added_facts=(CandidateFact("Unbekannt.", "e99"),)),
            id="unknown_entity_handle",
        ),
        pytest.param(
            TurnChangeCandidate(removed_links=(CandidateRemoval("l99"),)),
            id="unknown_link_handle",
        ),
        pytest.param(
            TurnChangeCandidate(removed_facts=(CandidateRemoval("f99"),)),
            id="unknown_fact_handle",
        ),
        pytest.param(
            TurnChangeCandidate(scene=(CandidateSceneReference("nirgendwo"),)),
            id="unknown_scene_reference",
        ),
        pytest.param(
            TurnChangeCandidate(
                entity_updates=(CandidateEntityUpdate("e99", (CandidateCondition("x"),)),)
            ),
            id="update_of_an_unknown_entity",
        ),
    ],
)
def test_an_unknown_reference_drops_only_that_item(candidate) -> None:
    """Regular behavior (TASK-091): the rest of the proposal still goes through."""
    diagnostics = FakeDiagnosticsLog()

    result = approve(candidate, diagnostics)

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    assert [type(event) for event in diagnostics.recorded] == [
        ProposalItemDropped,
        ProposalPartiallyApproved,
        ProposalApproved,
    ]


def test_valid_items_survive_next_to_an_item_with_an_unknown_reference() -> None:
    result = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("wald", EntityKind.LOCATION, "Wald"),),
            added_facts=(
                CandidateFact("Unbekannt.", "e99"),
                CandidateFact("Der Wald ist dunkel.", "wald"),
            ),
            scene=(
                CandidateSceneReference("nirgendwo"),
                CandidateSceneReference("wald"),
            ),
        )
    )

    assert isinstance(result, Success)
    kinds = [type(change) for change in result.data.approved.changes]
    assert kinds == [CreateEntity, AddFact, SetSceneLocations]


def test_a_local_reference_may_not_shadow_an_existing_handle() -> None:
    shadow = handle_of(w.MAREN)

    result = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity(shadow, EntityKind.ITEM, "Fälschung"),),
            added_facts=(CandidateFact("Es regnet."), CandidateFact("Fälschung!", shadow)),
        )
    )

    assert isinstance(result, Success)
    assert [type(change) for change in result.data.approved.changes] == [AddFact]
    assert result.data.approved.changes[0].fact.statement == "Es regnet."


def test_a_rejected_local_reference_logs_area_and_shape_only() -> None:
    diagnostics = FakeDiagnosticsLog()

    approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity(handle_of(w.MAREN), EntityKind.ITEM, "Fälschung"),)
        ),
        diagnostics,
    )

    (event,) = _dropped(diagnostics)
    assert (event.area, event.index, event.ref_shape) == (
        "new_entities",
        0,
        RefShape.HANDLE,
    )
    assert event.entity_kind is EntityKind.ITEM
    text = repr(without_content_id(event))
    assert handle_of(w.MAREN) not in text
    assert "Fälschung" not in text


def test_a_domain_violation_drops_only_that_item() -> None:
    """A character is not a place, so it cannot be located in another character."""
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(
                    handle_of(w.MAREN), handle_of(w.WIRT), RelationKind.LOCATED_IN
                ),
            ),
            added_facts=(CandidateFact("Es regnet."),),
        ),
        diagnostics,
    )

    assert isinstance(result, Success)
    assert [type(change) for change in result.data.approved.changes] == [AddFact]
    (event,) = _dropped(diagnostics)
    assert event.code is InvariantCode.LOCATED_IN_TARGET_NOT_LOCATION


def test_the_approved_set_can_actually_be_applied_to_the_state() -> None:
    result = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("wald", EntityKind.LOCATION, "Schwarzwald"),),
            scene=(CandidateSceneReference("wald"),),
        )
    )

    assert isinstance(result, Success)
    advanced = state().apply(result.data.approved)
    assert advanced.revision == StateRevision(2)
    assert len(advanced.world.scene_location_ids) == 1


def test_the_model_reasons_stay_readable_on_the_transient_proposal() -> None:
    """Asking for justifications would be pointless if nobody could read them."""
    result = approve(
        TurnChangeCandidate(
            added_facts=(
                CandidateFact("Es regnet.", evidence="Regen schlug ihr entgegen."),
            )
        )
    )

    assert isinstance(result, Success), result
    change = result.data.proposed.changes[0]
    assert change.evidence.source == "turn_extraction"
    assert change.evidence.excerpt == "Regen schlug ihr entgegen."


def test_a_change_without_a_justification_is_still_approved() -> None:
    result = approve(
        TurnChangeCandidate(added_facts=(CandidateFact("Es regnet."),))
    )

    assert isinstance(result, Success), result
    assert result.data.proposed.changes[0].evidence.excerpt is None


@pytest.mark.parametrize(
    ("value", "shape"),
    [
        ("e3", RefShape.HANDLE),
        ("l5", RefShape.HANDLE),
        ("f13", RefShape.HANDLE),
        ("ne1", RefShape.LOCAL),
        ("wald2", RefShape.LOCAL),
        ("Maren die Wirtin", RefShape.NAME_LIKE),
        ("Wirt", RefShape.NAME_LIKE),
        ("", RefShape.OTHER),
        ("e3/x", RefShape.OTHER),
        ("12", RefShape.OTHER),
    ],
)
def test_ref_shape_classifies_without_keeping_the_value(value, shape) -> None:
    assert ref_shape(value) is shape


def test_a_dropped_item_logs_area_and_ref_shape_but_never_the_ref_value() -> None:
    diagnostics = FakeDiagnosticsLog()

    approve(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Unbekannt.", "Geheimer Name"),),
            scene=(CandidateSceneReference("e99"),),
        ),
        diagnostics,
    )

    dropped = _dropped(diagnostics)
    assert [(e.area, e.ref_shape) for e in dropped] == [
        ("added_facts", RefShape.NAME_LIKE),
        ("scene", RefShape.HANDLE),
    ]
    text = repr([without_content_id(event) for event in dropped])
    assert "Geheimer Name" not in text
    assert "e99" not in text


def test_a_self_referencing_link_is_dropped_not_raised() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(handle_of(w.MAREN), handle_of(w.MAREN), RelationKind.KNOWS),
            )
        ),
        diagnostics,
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    (event,) = _dropped(diagnostics)
    assert event.code is InvariantCode.LINK_SELF_REFERENCE
    assert (event.area, event.index) == ("added_links", 0)


def test_a_forbidden_link_quantity_is_dropped() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(
                    handle_of(w.MAREN), handle_of(w.WIRT), RelationKind.KNOWS, quantity=2
                ),
            )
        ),
        diagnostics,
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    (event,) = _dropped(diagnostics)
    assert event.code is InvariantCode.LINK_QUANTITY_KIND


def test_a_domain_drop_names_code_item_and_kinds_of_the_link() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("ne1", EntityKind.ITEM, "Fälschung"),),
            added_links=(
                CandidateLink(handle_of(w.MAREN), handle_of(w.WIRT), RelationKind.KNOWS),
                CandidateLink(handle_of(w.SWORD), "ne1", RelationKind.POSSESSES),
            ),
            added_facts=(CandidateFact("Es regnet."),),
        ),
        diagnostics,
    )

    assert isinstance(result, Success)
    # The second link places the new item at the scene (STORY-024).
    assert [type(c) for c in result.data.approved.changes] == [
        CreateEntity, AddLink, AddFact, AddLink,
    ]
    (event,) = _dropped(diagnostics)
    assert event.code is InvariantCode.POSSESSES_SOURCE_NOT_ACTOR
    assert (event.area, event.index) == ("added_links", 1)
    assert event.link_kind is RelationKind.POSSESSES
    assert (event.source_kind, event.target_kind) == (EntityKind.ITEM, EntityKind.ITEM)
    assert (event.source_new, event.target_new) == (False, True)
    fields = event.log_fields()
    assert fields["code"] == "possesses_source_not_actor"
    assert fields["link_kind"] == "possesses"
    assert "content_id" in fields
    assert "Fälschung" not in repr(fields)


def test_a_scene_item_that_is_no_location_is_dropped_and_the_previous_scene_stays() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(scene=(CandidateSceneReference(handle_of(w.MAREN)),)),
        diagnostics,
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()  # no SetSceneLocations: the old scene stays
    (event,) = _dropped(diagnostics)
    assert event.code is InvariantCode.SCENE_NOT_LOCATION
    assert (event.area, event.index) == ("scene", 0)


def test_the_valid_part_of_a_scene_is_kept() -> None:
    changes = operations(
        TurnChangeCandidate(
            scene=(
                CandidateSceneReference(handle_of(w.TAVERN)),
                CandidateSceneReference(handle_of(w.MAREN)),
            )
        )
    )

    assert changes == (SetSceneLocations((w.TAVERN,)),)


def test_a_dropped_new_entity_takes_links_facts_and_scene_entries_with_it() -> None:
    """A new entity whose local reference is unusable drags everything that names it."""
    diagnostics = FakeDiagnosticsLog()
    shadow = handle_of(w.WIRT, True)

    result = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity(shadow, EntityKind.LOCATION, "Schatten"),
                CandidateEntity("ok", EntityKind.LOCATION, "See"),
            ),
            entity_updates=(CandidateEntityUpdate(shadow, (CandidateCondition("y"),)),),
            added_links=(
                CandidateLink(handle_of(w.ALMA, True), shadow, RelationKind.KNOWS),
                CandidateLink(handle_of(w.MAREN, True), "ok", RelationKind.KNOWS),
            ),
            added_facts=(CandidateFact("Etwas.", shadow), CandidateFact("Anderes.", "ok")),
            scene=(CandidateSceneReference(shadow), CandidateSceneReference("ok")),
        ),
        diagnostics,
        wide=True,
    )

    assert isinstance(result, Success)
    kinds = [type(c) for c in result.data.approved.changes]
    # Only the unrelated new place, the fact about it and the scene entry stay;
    # Maren knowing a place is rejected by the domain on its own.
    assert kinds == [CreateEntity, AddFact, SetSceneLocations]
    dropped = {(e.area, e.index): e for e in _dropped(diagnostics)}
    assert set(dropped) == {
        ("new_entities", 0),
        ("entity_updates", 0),
        ("added_links", 0),
        ("added_links", 1),
        ("added_facts", 0),
        ("scene", 0),
    }
    for key in (("entity_updates", 0), ("added_links", 0), ("added_facts", 0), ("scene", 0)):
        assert dropped[key].dependency == ("new_entities", 0)
    assert dropped[("added_links", 1)].code is InvariantCode.KNOWS_REQUIRES_ACTORS


def test_a_dropped_new_entity_keeps_unrelated_items() -> None:
    result = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity(handle_of(w.MAREN, True), EntityKind.ITEM, "Fälschung"),),
            added_facts=(CandidateFact("Es regnet."),),
        )
    )

    assert isinstance(result, Success)
    assert [type(c) for c in result.data.approved.changes] == [AddFact]


def test_a_move_pair_is_kept_when_both_halves_are_valid() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(handle_of(w.MAREN, True), handle_of(w.CAPITAL, True), RelationKind.LOCATED_IN),
            ),
            removed_links=(CandidateRemoval(link_handle_of(w.sid("l-maren-tavern"), True)),),
        ),
        diagnostics,
        wide=True,
    )

    assert isinstance(result, Success)
    assert [type(c) for c in result.data.approved.changes] == [RemoveLink, AddLink]
    assert _dropped(diagnostics) == []


def test_a_failing_new_place_leaves_the_old_one_in_place() -> None:
    """The move is a pair: if the new located_in fails, the old one stays."""
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(handle_of(w.MAREN, True), handle_of(w.WIRT, True), RelationKind.LOCATED_IN),
            ),
            removed_links=(CandidateRemoval(link_handle_of(w.sid("l-maren-tavern"), True)),),
        ),
        diagnostics,
        wide=True,
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    dropped = {(e.area, e.index): e for e in _dropped(diagnostics)}
    assert dropped[("added_links", 0)].code is InvariantCode.LOCATED_IN_TARGET_NOT_LOCATION
    assert dropped[("removed_links", 0)].dependency == ("added_links", 0)


def test_two_places_for_one_thing_in_one_proposal_drop_both() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("a", EntityKind.LOCATION, "Ort A"),),
            added_links=(
                CandidateLink(handle_of(w.ALMA, True), "a", RelationKind.LOCATED_IN),
                CandidateLink(handle_of(w.ALMA, True), handle_of(w.CAPITAL, True), RelationKind.LOCATED_IN),
                CandidateLink(handle_of(w.BRUDER, True), "a", RelationKind.LOCATED_IN),
            ),
            removed_links=(
                CandidateRemoval(link_handle_of(w.sid("l-alma-forest"), True)),
                CandidateRemoval(link_handle_of(w.sid("l-bruder-capital"), True)),
            ),
        ),
        diagnostics,
        wide=True,
    )

    assert isinstance(result, Success)
    # Alma's two contradicting moves are gone (with their removal); Bruder's stays.
    changes = result.data.approved.changes
    assert [type(c) for c in changes] == [CreateEntity, RemoveLink, AddLink]
    assert changes[1].link_id == w.sid("l-bruder-capital")
    dropped = {(e.area, e.index) for e in _dropped(diagnostics)}
    assert dropped == {("added_links", 0), ("added_links", 1), ("removed_links", 0)}
    assert {e.code for e in _dropped(diagnostics) if e.area == "added_links"} <= {
        InvariantCode.LOCATED_IN_DUPLICATE
    }


def test_of_two_possessors_for_one_thing_in_one_proposal_the_last_counts() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(handle_of(w.ALMA, True), handle_of(w.LAMP, True), RelationKind.POSSESSES),
                CandidateLink(handle_of(w.WIRT, True), handle_of(w.LAMP, True), RelationKind.POSSESSES),
                CandidateLink(handle_of(w.WIRT, True), handle_of(w.SWORD, True), RelationKind.POSSESSES),
            ),
            removed_links=(CandidateRemoval(link_handle_of(w.sid("l-maren-sword"), True)),),
        ),
        diagnostics,
        wide=True,
    )

    assert isinstance(result, Success)
    changes = result.data.approved.changes
    added = [(c.link.source_id, c.link.target_id) for c in changes if isinstance(c, AddLink)]
    assert sorted(added, key=str) == sorted([(w.WIRT, w.LAMP), (w.WIRT, w.SWORD)], key=str)
    # The lamp leaves its old container without the proposal saying so.
    assert {c.link_id for c in changes if isinstance(c, RemoveLink)} == {
        w.sid("l-maren-sword"),
        w.sid("l-tavern-lamp"),
    }
    assert {(e.area, e.index, e.cause) for e in _dropped(diagnostics)} == {
        ("added_links", 0, DropCause.SUPERSEDED),
    }


def test_a_clash_with_the_existing_world_drops_only_the_new_item() -> None:
    """A second place for Maren without removing the first conflicts with the world."""
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(handle_of(w.MAREN, True), handle_of(w.CAPITAL, True), RelationKind.LOCATED_IN),
                CandidateLink(handle_of(w.ALMA, True), handle_of(w.WIRT, True), RelationKind.KNOWS),
            ),
        ),
        diagnostics,
        wide=True,
    )

    assert isinstance(result, Success)
    (event,) = _dropped(diagnostics)
    assert event.code is InvariantCode.LOCATED_IN_DUPLICATE
    assert [(e.area, e.index) for e in [event]] == [("added_links", 0)]


def test_everything_invalid_is_still_a_success_with_an_empty_change_set() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(handle_of(w.MAREN, True), handle_of(w.MAREN, True), RelationKind.KNOWS),
            ),
            added_facts=(CandidateFact("Unbekannt.", "e99"),),
            scene=(CandidateSceneReference(handle_of(w.MAREN, True)),),
        ),
        diagnostics,
        wide=True,
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    assert len(_dropped(diagnostics)) == 3


def test_a_warning_with_counts_is_recorded_only_when_something_was_dropped() -> None:
    clean = FakeDiagnosticsLog()
    approve(TurnChangeCandidate(added_facts=(CandidateFact("Es regnet."),)), clean)
    assert not [e for e in clean.recorded if isinstance(e, ProposalPartiallyApproved)]

    mixed = FakeDiagnosticsLog()
    approve(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Es regnet."), CandidateFact("Unbekannt.", "e99")),
        ),
        mixed,
    )
    (summary,) = [e for e in mixed.recorded if isinstance(e, ProposalPartiallyApproved)]
    assert (summary.approved, summary.dropped) == (1, 1)
    assert summary.log_name() == "proposal_partially_approved"
    assert summary.log_fields() == {"proposal": "turn", "approved": 1, "dropped": 1}


def test_every_approved_turn_records_its_counts() -> None:
    clean = FakeDiagnosticsLog()
    approve(
        TurnChangeCandidate(added_facts=(CandidateFact("Es regnet."), CandidateFact("Es donnert."))),
        clean,
    )
    assert clean.recorded == [ProposalApproved(approved=2, dropped=0)]
    assert clean.recorded[0].log_name() == "proposal_approved"
    assert clean.recorded[0].log_level().value == "info"
    assert clean.recorded[0].log_fields() == {"proposal": "turn", "approved": 2, "dropped": 0}

    mixed = FakeDiagnosticsLog()
    approve(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Es regnet."), CandidateFact("Unbekannt.", "e99")),
        ),
        mixed,
    )
    (counts,) = [e for e in mixed.recorded if isinstance(e, ProposalApproved)]
    assert (counts.approved, counts.dropped) == (1, 1)


def test_dropped_item_texts_go_only_to_the_content_log() -> None:
    diagnostics = FakeDiagnosticsLog()

    approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("ne1", EntityKind.ITEM, "GEHEIMNAME"),),
            added_links=(
                CandidateLink(handle_of(w.SWORD, True), "ne1", RelationKind.POSSESSES),
            ),
            added_facts=(CandidateFact("GEHEIMTEXT", "Phantasiename"),),
        ),
        diagnostics,
        wide=True,
    )

    events = repr(diagnostics.recorded) + repr(diagnostics.traced)
    for secret in ("GEHEIMNAME", "GEHEIMTEXT", "Phantasiename"):
        assert secret not in events
    stored = [texts for kind, _, texts in diagnostics.contents if kind.endswith("dropped")]
    assert "GEHEIMTEXT" in repr(stored)
    ids = {e.content_id for e in _dropped(diagnostics) if e.content_id is not None}
    assert ids <= {ref.content_id for _, ref, _ in diagnostics.contents}
    assert all(e.content_id is not None for e in _dropped(diagnostics))


def test_a_consumed_item_is_deactivated_in_the_turn_that_consumed_it() -> None:
    changes = operations(
        TurnChangeCandidate(
            deactivated_entities=(CandidateRemoval(handle_of(w.SWORD), "Das Schwert zerbricht."),)
        )
    )

    assert changes == (DeactivateEntity(w.SWORD, StorySequence(2), InactiveReason.USED_UP),)


def test_only_items_can_be_deactivated_by_a_turn() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            deactivated_entities=(
                CandidateRemoval(handle_of(w.WIRT)),
                CandidateRemoval(handle_of(w.SWORD)),
            )
        ),
        diagnostics,
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == (DeactivateEntity(w.SWORD, StorySequence(2), InactiveReason.USED_UP),)
    dropped = {(e.area, e.index): e for e in _dropped(diagnostics)}
    assert dropped[("deactivated_entities", 0)].code is InvariantCode.DEACTIVATE_NOT_ALLOWED


def test_an_unknown_handle_for_a_deactivation_is_dropped() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(deactivated_entities=(CandidateRemoval("e999"),)), diagnostics
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    assert [(e.area, e.code) for e in _dropped(diagnostics)] == [
        ("deactivated_entities", InvariantCode.ENTITY_UNKNOWN)
    ]


def test_putting_an_item_down_is_kept_as_a_pair() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(CandidateLink(handle_of(w.SWORD), handle_of(w.TAVERN), RelationKind.LOCATED_IN),),
            removed_links=(CandidateRemoval(link_handle_of(w.sid("l-maren-sword"))),),
        ),
        diagnostics,
    )

    assert isinstance(result, Success)
    assert [type(c) for c in result.data.approved.changes] == [RemoveLink, AddLink]
    assert _dropped(diagnostics) == []


def test_a_failing_place_keeps_the_item_with_its_owner() -> None:
    """The put-down is a pair: if the new place fails, the owner keeps the item."""
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(CandidateLink(handle_of(w.SWORD), handle_of(w.WIRT), RelationKind.LOCATED_IN),),
            removed_links=(CandidateRemoval(link_handle_of(w.sid("l-maren-sword"))),),
        ),
        diagnostics,
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    dropped = {(e.area, e.index): e for e in _dropped(diagnostics)}
    assert dropped[("added_links", 0)].code is InvariantCode.LOCATED_IN_TARGET_NOT_LOCATION
    assert dropped[("removed_links", 0)].dependency == ("added_links", 0)


def test_handing_an_item_over_is_kept_as_a_pair() -> None:
    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(handle_of(w.ALMA, True), handle_of(w.SWORD, True), RelationKind.POSSESSES),
            ),
            removed_links=(CandidateRemoval(link_handle_of(w.sid("l-maren-sword"), True)),),
        ),
        wide=True,
    )

    assert isinstance(result, Success)
    assert [type(c) for c in result.data.approved.changes] == [RemoveLink, AddLink]


def test_a_failing_new_owner_keeps_the_old_one() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(handle_of(w.TAVERN, True), handle_of(w.SWORD, True), RelationKind.POSSESSES),
            ),
            removed_links=(CandidateRemoval(link_handle_of(w.sid("l-maren-sword"), True)),),
        ),
        diagnostics,
        wide=True,
    )

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    dropped = {(e.area, e.index): e for e in _dropped(diagnostics)}
    assert dropped[("removed_links", 0)].dependency == ("added_links", 0)


def test_a_destroyed_item_is_gone_from_the_next_turns_context() -> None:
    """Whole flow: approved turn, applied to the game, next prompt context."""
    result = approve(
        TurnChangeCandidate(
            deactivated_entities=(CandidateRemoval(handle_of(w.SWORD), "Das Schwert zerbricht."),)
        )
    )
    assert isinstance(result, Success)
    after = state().apply(result.data.approved)

    context = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(after, (w.MAREN,), "Ich suche mein Silberschwert.")
    )

    assert isinstance(context, Success)
    assert w.SWORD not in {item.id for item in context.data.entities}
    assert after.world.entity(w.SWORD).inactive_at == StorySequence(2)


@pytest.mark.parametrize(
    ("classified", "stored"),
    [
        (CandidateLifetime.SCENE, FactLifetime.SCENE),
        (CandidateLifetime.PERMANENT, FactLifetime.PERMANENT),
    ],
)
def test_the_lifetime_goes_into_the_fact(classified, stored) -> None:
    changes = operations(
        TurnChangeCandidate(added_facts=(CandidateFact("Es regnet.", lifetime=classified),))
    )

    (added,) = [change for change in changes if isinstance(change, AddFact)]
    assert added.fact.lifetime is stored


def test_a_momentary_fact_alone_is_dropped_and_reported_without_its_text() -> None:
    diagnostics = FakeDiagnosticsLog()
    candidate = TurnChangeCandidate(
        added_facts=(
            CandidateFact("GEHEIMTEXT", lifetime=CandidateLifetime.MOMENTARY),
            CandidateFact("Es regnet."),
        )
    )

    result = approve(candidate, diagnostics)

    assert isinstance(result, Success), result
    changes = result.data.approved.changes
    assert [change.fact.statement for change in changes] == ["Es regnet."]
    (event,) = _dropped(diagnostics)
    assert (event.area, event.index, event.code) == (
        "added_facts",
        0,
        InvariantCode.MOMENTARY_FACT,
    )
    (counts,) = [e for e in diagnostics.recorded if isinstance(e, ProposalApproved)]
    assert (counts.approved, counts.dropped) == (1, 1)
    assert "GEHEIMTEXT" not in repr(diagnostics.recorded) + repr(diagnostics.traced)


# ------------------------------------------------------------ scene facts


def _scene_world(*scene: str) -> WorldState:
    places = tuple(
        WorldEntity(sid(name), EntityKind.LOCATION, name) for name in ("hall", "yard")
    )
    return WorldState(
        entities=places,
        facts=(
            Fact(sid("door"), "Die Tür steht offen.", lifetime=FactLifetime.SCENE),
            Fact(sid("war"), "Es herrscht Krieg."),
            Fact(
                sid("old"),
                "Alt.",
                lifetime=FactLifetime.SCENE,
                inactive_at=StorySequence(1),
            ),
        ),
        scene_location_ids=tuple(sid(name) for name in scene),
    )


def _approve_scene(
    candidate: TurnChangeCandidate,
    world: WorldState | None = None,
    sequence: StorySequence | None = StorySequence(3),
    diagnostics: FakeDiagnosticsLog | None = None,
):
    result = build_approve_world_changes(diagnostics=diagnostics or FakeDiagnosticsLog()).apply(
        ApproveWorldChangesRequest(
            world=world or _scene_world("hall"),
            candidate=candidate,
            origin=ProposalOrigin.TURN,
            entity_handles={"e1": sid("hall"), "e2": sid("yard")},
            fact_handles={"f1": sid("door")},
            sequence=sequence,
        )
    )
    assert isinstance(result, Success), result
    return result.data


def _scene(*references: str) -> tuple[CandidateSceneReference, ...]:
    return tuple(CandidateSceneReference(reference) for reference in references)


def test_leaving_the_main_location_deactivates_the_scene_facts_after_the_scene() -> None:
    diagnostics = FakeDiagnosticsLog()

    approved = _approve_scene(TurnChangeCandidate(scene=_scene("e2")), diagnostics=diagnostics)

    assert [item.operation for item in approved.operations] == [
        SetSceneLocations((sid("yard"),))
    ]
    assert approved.expired == (DeactivateFact(sid("door"), StorySequence(3)),)
    (counts,) = [e for e in diagnostics.recorded if isinstance(e, ProposalApproved)]
    assert (counts.approved, counts.dropped) == (1, 0)


@pytest.mark.parametrize(
    "references", [("e1", "e2"), ("e2", "e1"), (), ("e99",)],
    ids=["added-place", "other-order-old-is-secondary", "no-scene", "dropped-scene"],
)
def test_the_scene_facts_stay_while_the_scene_does_not_change(references) -> None:
    approved = _approve_scene(TurnChangeCandidate(scene=_scene(*references)))

    assert approved.expired == ()


def test_another_order_of_the_same_places_is_no_change() -> None:
    approved = _approve_scene(
        TurnChangeCandidate(scene=_scene("e2", "e1")), _scene_world("hall", "yard")
    )

    assert approved.expired == ()


@pytest.mark.parametrize(
    "again",
    [
        CandidateEntity("again", EntityKind.LOCATION, "Hall"),
        CandidateEntity("again", EntityKind.LOCATION, "Große Halle", same_as="e1"),
    ],
    ids=["same-name", "same-as"],
)
def test_the_scene_place_proposed_again_as_new_is_no_change_of_scene(again) -> None:
    approved = _approve_scene(
        TurnChangeCandidate(new_entities=(again,), scene=_scene("again"))
    )

    assert not [i for i in approved.operations if isinstance(i.operation, CreateEntity)]
    assert approved.expired == ()


def test_without_a_previous_scene_nothing_expires() -> None:
    approved = _approve_scene(TurnChangeCandidate(scene=_scene("e2")), _scene_world())

    assert approved.expired == ()


def test_without_a_turn_number_nothing_expires() -> None:
    approved = _approve_scene(TurnChangeCandidate(scene=_scene("e2")), sequence=None)

    assert approved.expired == ()


def test_a_scene_fact_of_the_changing_turn_stays() -> None:
    approved = _approve_scene(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Es zieht.", lifetime=CandidateLifetime.SCENE),),
            scene=_scene("e2"),
        )
    )

    assert [op.fact_id for op in approved.expired] == [sid("door")]


def test_a_fact_removed_by_the_same_proposal_is_not_deactivated_too() -> None:
    approved = _approve_scene(
        TurnChangeCandidate(removed_facts=(CandidateRemoval("f1"),), scene=_scene("e2"))
    )

    assert approved.expired == ()
    assert RemoveFact(sid("door")) in [item.operation for item in approved.operations]


def test_the_expiry_is_committed_but_is_no_proposal_of_the_model() -> None:
    game_state = state()
    fact = Fact(sid("f-scene"), "Die Tür steht offen.", lifetime=FactLifetime.SCENE)
    world = replace(game_state.world, facts=(*game_state.world.facts, fact))
    forest = handle_of(w.FOREST, True)
    result = build_approve_story_turn_changes().apply(
        ApproveStoryTurnChangesRequest(
            replace(game_state, world=world),
            ExtractedTurnChanges(
                TurnChangeCandidate(scene=_scene(forest)), projection(True)
            ),
        )
    )

    assert isinstance(result, Success), result
    expiry = DeactivateFact(fact.id, StorySequence(game_state.story.current_turn_sequence + 1))
    assert result.data.approved.changes[-1] == expiry
    assert [change.operation for change in result.data.proposed.changes] == list(
        result.data.approved.changes[:-1]
    )
