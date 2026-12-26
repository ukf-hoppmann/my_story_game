from __future__ import annotations

from story_game.application.diagnostics import (
    CleanCause,
    DropCause,
    ProposalApproved,
    ProposalItemCleaned,
    ProposalItemDropped,
    ProposalOrigin,
    ProposalPartiallyApproved,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateLink,
    TurnChangeCandidate,
)
from story_game.application.world_approval.approval_data import Drop, DroppedItem
from story_game.application.world_approval.report_changes import (
    ReportChanges,
    ReportChangesRequest,
)
from story_game.application.world_approval.report_cleaned_items import (
    CleanedItem,
    ReportCleanedItems,
)
from story_game.domain import EntityKind, RelationKind, WorldState
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid


def _report(drops, cleaned=()):
    diagnostics = FakeDiagnosticsLog()
    candidate = TurnChangeCandidate(
        new_entities=(CandidateEntity("n1", EntityKind.LOCATION, "Turm"),),
        added_links=(CandidateLink("n1", "x", RelationKind.LOCATED_IN),),
    )
    dropped = ReportChanges(diagnostics, ReportCleanedItems(diagnostics)).apply(
        ReportChangesRequest(
            ProposalOrigin.TURN,
            WorldState(),
            candidate,
            {"n1": sid("turm")},
            drops,
            cleaned,
        )
    ).data
    return dropped, diagnostics


def _events(diagnostics, kind):
    return [event for event in diagnostics.recorded if isinstance(event, kind)]


def test_dropped_items_come_in_area_order_with_their_details() -> None:
    dropped, diagnostics = _report(
        {
            ("added_links", 0): Drop(DropCause.UNKNOWN_REFERENCE),
            ("new_entities", 0): Drop(DropCause.DUPLICATE_NAME),
        }
    )

    assert dropped == (
        DroppedItem("new_entities", 0, DropCause.DUPLICATE_NAME),
        DroppedItem("added_links", 0, DropCause.UNKNOWN_REFERENCE),
    )
    entity, link = _events(diagnostics, ProposalItemDropped)
    assert entity.entity_kind is EntityKind.LOCATION
    assert (link.source_kind, link.source_new, link.target_kind) == (
        EntityKind.LOCATION,
        True,
        None,
    )
    [partly] = _events(diagnostics, ProposalPartiallyApproved)
    assert (partly.approved, partly.dropped) == (0, 2)


def test_a_dropped_item_is_not_also_reported_as_cleaned() -> None:
    _, diagnostics = _report(
        {("new_entities", 0): Drop(DropCause.BODY_PART)},
        (
            CleanedItem(("new_entities", 0), CleanCause.HANDLE_IN_TEXT, ("e1",)),
            CleanedItem(("added_links", 0), CleanCause.HANDLE_IN_TEXT, ("e2",)),
        ),
    )

    [cleaned] = _events(diagnostics, ProposalItemCleaned)
    assert cleaned.area == "added_links"


def test_without_drops_only_the_counts_are_recorded() -> None:
    dropped, diagnostics = _report({})

    assert dropped == ()
    assert not _events(diagnostics, ProposalPartiallyApproved)
    [approved] = _events(diagnostics, ProposalApproved)
    assert (approved.approved, approved.dropped) == (2, 0)
