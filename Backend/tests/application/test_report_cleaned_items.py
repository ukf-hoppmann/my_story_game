from __future__ import annotations

from story_game.application.diagnostics import (
    CleanCause,
    ContentRef,
    ProposalItemCleaned,
    ProposalOrigin,
)
from story_game.application.world_approval.report_cleaned_items import (
    CleanedItem,
    ReportCleanedItems,
    ReportCleanedItemsRequest,
)


class Capture:
    def __init__(self) -> None:
        self.recorded: list[object] = []
        self.texts: list[dict[str, object]] = []

    def record(self, event) -> None:
        self.recorded.append(event)

    def trace(self, step: str, **fields: object) -> None:
        raise AssertionError("not expected")

    def content(self, kind: str, **texts: object) -> ContentRef:
        self.texts.append({"kind": kind, **texts})
        return ContentRef(f"c{len(self.texts)}")


def test_each_cleaned_item_is_reported_without_model_text() -> None:
    capture = Capture()

    ReportCleanedItems(capture).apply(
        ReportCleanedItemsRequest(
            ProposalOrigin.TURN,
            (CleanedItem(("entity_updates", 2), CleanCause.MOMENTARY_CONDITION, ("lächelt", "steht")),),
        )
    )

    (event,) = capture.recorded
    assert event == ProposalItemCleaned(
        area="entity_updates", index=2, cause=CleanCause.MOMENTARY_CONDITION, count=2,
        content_id="c1",
    )
    assert event.log_name() == "proposal_item_cleaned"
    assert event.log_fields() == {
        "proposal": "turn", "area": "entity_updates", "index": 2,
        "cause": "momentary_condition", "count": 2, "content_id": "c1",
    }
    assert capture.texts == [
        {
            "kind": "approve_world_changes.cleaned", "area": "entity_updates", "index": 2,
            "cause": "momentary_condition", "removed": ["lächelt", "steht"],
        }
    ]


def test_nothing_removed_reports_nothing() -> None:
    capture = Capture()

    ReportCleanedItems(capture).apply(
        ReportCleanedItemsRequest(
            ProposalOrigin.TURN,
            (CleanedItem(("new_entities", 0), CleanCause.MOMENTARY_CONDITION, ()),),
        )
    )

    assert capture.recorded == [] and capture.texts == []
