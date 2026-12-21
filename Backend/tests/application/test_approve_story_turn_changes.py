from __future__ import annotations

import pytest

from story_game.application import Failure, Success
from story_game.application.approve_story_turn_changes import (
    ApproveStoryTurnChanges,
    ApproveStoryTurnChangesRequest,
)
from story_game.application.extract_story_turn_changes import ExtractedTurnChanges
from story_game.application.llm import (
    CandidateEntity,
    CandidateEntityUpdate,
    CandidateFact,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    TurnChangeCandidate,
)
from story_game.application.story_prompt_sections import extraction_projection
from story_game.application.story_turn_context import (
    SelectStoryTurnContextRequest,
    build_story_turn_context_selection,
)
from story_game.application.diagnostics import (
    ProposalItemDropped,
    ProposalRejected,
    RefShape,
    ref_shape,
)
from story_game.application.story_turn_errors import StoryTurnErrorKind
from story_game.domain import (
    ActorRole,
    AddFact,
    AddLink,
    CreateEntity,
    EntityKind,
    RelationKind,
    RemoveFact,
    RemoveLink,
    SetSceneLocations,
    StateRevision,
    UpdateEntity,
)
from tests.application import turn_context_world as w
from tests.application.diagnostics_double import FakeDiagnosticsLog


def state():
    return w.game_state((w.TAVERN,), "Maren sitzt am Feuer.")


def projection():
    result = build_story_turn_context_selection().apply(
        SelectStoryTurnContextRequest(state(), (w.MAREN,), "Ich gehe hinaus.")
    )
    assert isinstance(result, Success), result
    return extraction_projection(result.data)


def handle_of(entity_id) -> str:
    found = projection().entity_handles
    return next(handle for handle, value in found.items() if value == entity_id)


def link_handle_of(link_id) -> str:
    found = projection().link_handles
    return next(handle for handle, value in found.items() if value == link_id)


def fact_handle_of(fact_id) -> str:
    found = projection().fact_handles
    return next(handle for handle, value in found.items() if value == fact_id)


def approve(candidate: TurnChangeCandidate, diagnostics=None):
    ids = iter(f"new-{number}" for number in range(1, 20))
    from tests.ids import sid

    return ApproveStoryTurnChanges(
        lambda: sid(next(ids)), diagnostics or FakeDiagnosticsLog()
    ).apply(
        ApproveStoryTurnChangesRequest(
            state(), ExtractedTurnChanges(candidate, projection())
        )
    )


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
            new_entities=(CandidateEntity("wald", EntityKind.LOCATION, "Schwarzwald"),)
        )
    )

    assert len(changes) == 1
    assert isinstance(changes[0], CreateEntity)
    assert changes[0].entity.label == "Schwarzwald"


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

    assert len(changes) == 4
    assert all(isinstance(c, CreateEntity) and c.entity.actor is None for c in changes)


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
                CandidateEntityUpdate(handle_of(w.WIRT), description="Durchnässt."),
            )
        )
    )

    updated = next(change for change in changes if isinstance(change, UpdateEntity))
    assert updated.entity.description == "Durchnässt."
    assert updated.entity.label == "Bertram"
    assert updated.entity.aliases == ("der Wirt",)


@pytest.mark.parametrize(
    "candidate",
    [
        pytest.param(
            TurnChangeCandidate(
                new_entities=(
                    CandidateEntity("wald", EntityKind.LOCATION, "Wald"),
                    CandidateEntity("wald", EntityKind.LOCATION, "Anderer Wald"),
                )
            ),
            id="duplicate_local_reference",
        ),
    ],
)
def test_bad_references_discard_the_whole_proposal(candidate) -> None:
    result = approve(candidate)

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.INVALID_CANDIDATE_REFERENCE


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
                entity_updates=(CandidateEntityUpdate("e99", description="x"),)
            ),
            id="update_of_an_unknown_entity",
        ),
    ],
)
def test_an_unknown_reference_drops_only_that_item(candidate) -> None:
    """TEMPORARY (TASK-042): the rest of the proposal still goes through."""
    diagnostics = FakeDiagnosticsLog()

    result = approve(candidate, diagnostics)

    assert isinstance(result, Success)
    assert result.data.approved.changes == ()
    assert [type(event) for event in diagnostics.recorded] == [ProposalItemDropped]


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
    result = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity(handle_of(w.MAREN), EntityKind.ITEM, "Fälschung"),
            )
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.INVALID_CANDIDATE_REFERENCE


def test_a_rejected_reference_is_recorded_as_a_diagnostic_event() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            new_entities=(
                CandidateEntity("wald", EntityKind.LOCATION, "Wald"),
                CandidateEntity("wald", EntityKind.LOCATION, "Anderer Wald"),
            )
        ),
        diagnostics,
    )

    assert isinstance(result, Failure)
    assert len(diagnostics.recorded) == 1
    assert isinstance(diagnostics.recorded[0], ProposalRejected)


def test_a_domain_violation_discards_the_whole_proposal() -> None:
    """A character is not a place, so it cannot be located in another character."""
    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(
                    handle_of(w.MAREN), handle_of(w.WIRT), RelationKind.LOCATED_IN
                ),
            )
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.DOMAIN_REJECTION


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

    dropped = diagnostics.recorded
    assert [(e.area, e.ref_shape) for e in dropped] == [
        ("added_facts", RefShape.NAME_LIKE),
        ("scene", RefShape.HANDLE),
    ]
    assert "Geheimer Name" not in repr(dropped)
    assert "e99" not in repr(dropped)


def test_a_rejected_local_reference_logs_area_and_shape_only() -> None:
    diagnostics = FakeDiagnosticsLog()

    result = approve(
        TurnChangeCandidate(
            new_entities=(CandidateEntity(handle_of(w.MAREN), EntityKind.ITEM, "Fälschung"),)
        ),
        diagnostics,
    )

    assert isinstance(result, Failure)
    (event,) = diagnostics.recorded
    assert isinstance(event, ProposalRejected)
    assert (event.area, event.ref_shape) == ("new_entities", RefShape.HANDLE)
    assert handle_of(w.MAREN) not in repr(event)
    # Der Fehlertext an den Nutzer bleibt unverändert.
    assert handle_of(w.MAREN) in result.error.message


def test_a_self_referencing_link_is_a_normal_rejection_not_an_exception() -> None:
    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(
                    handle_of(w.MAREN), handle_of(w.MAREN), RelationKind.KNOWS
                ),
            )
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.DOMAIN_REJECTION
    assert result.error.message == "Eine Entitätsbeziehung darf nicht auf sich selbst zeigen"


def test_a_forbidden_link_quantity_is_a_normal_rejection() -> None:
    result = approve(
        TurnChangeCandidate(
            added_links=(
                CandidateLink(
                    handle_of(w.MAREN),
                    handle_of(w.WIRT),
                    RelationKind.KNOWS,
                    quantity=2,
                ),
            )
        )
    )

    assert isinstance(result, Failure)
    assert result.error.kind is StoryTurnErrorKind.DOMAIN_REJECTION



def _rejection(candidate: TurnChangeCandidate) -> ProposalRejected:
    diagnostics = FakeDiagnosticsLog()
    result = approve(candidate, diagnostics)
    assert isinstance(result, Failure)
    (event,) = diagnostics.recorded
    assert isinstance(event, ProposalRejected)
    return event


def test_a_domain_rejection_names_code_item_and_kinds_of_the_link() -> None:
    from story_game.domain import InvariantCode

    event = _rejection(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("ne1", EntityKind.ITEM, "Fälschung"),),
            added_links=(
                CandidateLink(handle_of(w.MAREN), handle_of(w.WIRT), RelationKind.KNOWS),
                CandidateLink(handle_of(w.SWORD), "ne1", RelationKind.POSSESSES),
            ),
            added_facts=(CandidateFact("Es regnet."),),
        )
    )

    assert event.code is InvariantCode.POSSESSES_SOURCE_NOT_ACTOR
    assert (event.area, event.index) == ("added_links", 1)
    assert event.link_kind is RelationKind.POSSESSES
    assert (event.source_kind, event.target_kind) == (EntityKind.ITEM, EntityKind.ITEM)
    assert (event.source_new, event.target_new) == (False, True)
    assert event.lost_items == 3  # 4 items in the proposal, one caused it
    assert event.reason == "Nur Akteure können Gegenstände besitzen"
    fields = event.log_fields()
    assert fields["code"] == "possesses_source_not_actor"
    assert fields["link_kind"] == "possesses"
    assert fields["source_kind"] == "item"
    assert "Fälschung" not in repr(fields)


def test_an_error_while_building_a_link_is_attributed_to_its_item() -> None:
    from story_game.domain import InvariantCode

    event = _rejection(
        TurnChangeCandidate(
            added_facts=(CandidateFact("Es regnet."),),
            added_links=(
                CandidateLink(handle_of(w.MAREN), handle_of(w.MAREN), RelationKind.KNOWS),
            ),
        )
    )

    assert event.code is InvariantCode.LINK_SELF_REFERENCE
    assert (event.area, event.index) == ("added_links", 0)
    assert event.link_kind is RelationKind.KNOWS
    assert event.source_kind is event.target_kind is EntityKind.CHARACTER
    assert event.source_new is event.target_new is False
    assert event.lost_items == 1


def test_a_scene_rejection_points_at_the_scene_item() -> None:
    from story_game.domain import InvariantCode

    event = _rejection(
        TurnChangeCandidate(
            scene=(
                CandidateSceneReference(handle_of(w.TAVERN)),
                CandidateSceneReference(handle_of(w.MAREN)),
            )
        )
    )

    assert event.code is InvariantCode.SCENE_NOT_LOCATION
    assert (event.area, event.index) == ("scene", 1)
    assert event.link_kind is None


def test_a_new_entity_is_matched_to_the_fact_it_breaks() -> None:
    from story_game.domain import InvariantCode

    event = _rejection(
        TurnChangeCandidate(
            new_entities=(CandidateEntity("ne1", EntityKind.ITEM, "Fälschung"),),
            added_links=(CandidateLink("ne1", handle_of(w.MAREN), RelationKind.KNOWS),),
        )
    )

    assert event.code is InvariantCode.KNOWS_REQUIRES_ACTORS
    assert (event.area, event.index) == ("added_links", 0)
    assert (event.source_new, event.target_new) == (True, False)
