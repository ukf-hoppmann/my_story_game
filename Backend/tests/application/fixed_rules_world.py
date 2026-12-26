"""A small invented world and helpers for the fixed approval rules (TASK-102)."""

from __future__ import annotations

from itertools import count

from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChangesRequest,
)
from story_game.application.diagnostics import (
    ProposalItemCleaned,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.llm import TurnChangeCandidate
from story_game.domain import (
    ActorProfile,
    ActorRole,
    EntityKind,
    EntityLink,
    Fact,
    FactLifetime,
    RelationKind,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

BRIN, HANS, WOLF, HALL, YARD, FLASK, BOOK = (
    sid(name) for name in ("brin", "hans", "wolf", "hall", "yard", "flask", "book")
)

HANDLES = {
    "e1": BRIN,
    "e2": HANS,
    "e3": WOLF,
    "e4": HALL,
    "e5": YARD,
    "e6": FLASK,
    "e7": BOOK,
}
LINK_HANDLES = {"l1": sid("l-brin-hall"), "l2": sid("l-wolf-hall"), "l3": sid("l-book-hall")}
FACT_HANDLES = {"f1": sid("f-fire"), "f2": sid("f-brin")}


def _entity(entity_id, kind, label, **more) -> WorldEntity:
    if kind is EntityKind.CHARACTER:
        more.setdefault("actor", ActorProfile(ActorRole.NEUTRAL))
    return WorldEntity(id=entity_id, kind=kind, label=label, **more)


def world() -> WorldState:
    return WorldState(
        entities=(
            _entity(BRIN, EntityKind.CHARACTER, "Brin", aliases=("die Wirtin",)),
            _entity(HANS, EntityKind.CHARACTER, "Hans"),
            _entity(WOLF, EntityKind.CREATURE, "Grauwolf"),
            _entity(HALL, EntityKind.LOCATION, "Halle"),
            _entity(YARD, EntityKind.LOCATION, "Hof"),
            _entity(FLASK, EntityKind.ITEM, "Trinkflasche"),
            _entity(BOOK, EntityKind.ITEM, "Kassenbuch"),
        ),
        links=(
            EntityLink(sid("l-brin-hall"), BRIN, HALL, RelationKind.LOCATED_IN),
            EntityLink(sid("l-wolf-hall"), WOLF, HALL, RelationKind.LOCATED_IN),
            EntityLink(sid("l-book-hall"), BOOK, HALL, RelationKind.LOCATED_IN),
            EntityLink(sid("l-brin-hans"), BRIN, HANS, RelationKind.KNOWS),
            EntityLink(
                sid("l-hans-brin"), HANS, BRIN, RelationKind.RELATED_TO,
                description="Vetter",
            ),
        ),
        facts=(
            Fact(sid("f-fire"), "Im Kamin brennt ein Feuer.", lifetime=FactLifetime.SCENE),
            Fact(sid("f-brin"), "Brin führt das Gasthaus.", subject_id=BRIN),
        ),
        scene_location_ids=(HALL,),
    )


class Approval:
    """The result of approving one candidate, with what was reported."""

    def __init__(self, candidate: TurnChangeCandidate, sequence: int | None = 3) -> None:
        numbers = count(1)
        self.diagnostics = FakeDiagnosticsLog()
        self.changes = build_approve_world_changes(
            lambda: sid(f"id-{next(numbers)}"), self.diagnostics
        ).apply(
            ApproveWorldChangesRequest(
                world=world(),
                candidate=candidate,
                origin=ProposalOrigin.TURN,
                entity_handles=HANDLES,
                link_handles=LINK_HANDLES,
                fact_handles=FACT_HANDLES,
                sequence=None if sequence is None else StorySequence(sequence),
            )
        ).data

    def state(self) -> WorldState:
        state = world()
        for item in self.changes.operations:
            state = state.apply_operation(item.operation)
        for operation in self.changes.expired:
            state = state.apply_operation(operation)
        return state

    @property
    def dropped(self) -> list[tuple]:
        return [(d.area, d.index, d.cause) for d in self.changes.dropped]

    @property
    def cleaned(self) -> list[tuple]:
        return [
            (e.area, e.index, e.cause, e.count)
            for e in self.diagnostics.recorded
            if isinstance(e, ProposalItemCleaned)
        ]

    def assert_no_text_logged(self, *texts: str) -> None:
        events = [
            e
            for e in self.diagnostics.recorded
            if isinstance(e, ProposalItemCleaned | ProposalItemDropped)
        ]
        for event in events:
            values = [
                str(value)
                for key, value in event.log_fields().items()
                if key != "content_id"
            ]
            for text in texts:
                assert not any(text in value for value in values), (text, values)
