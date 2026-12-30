"""An invented tavern world for the whereabouts of items (STORY-024)."""

from __future__ import annotations

from itertools import count

from story_game.application.diagnostics import (
    ProposalItemCleaned,
    ProposalItemDropped,
    ProposalOrigin,
)
from story_game.application.llm import (
    CandidateEntity,
    CandidateLink,
    CandidateRemoval,
    CandidateSceneReference,
    TurnChangeCandidate,
)
from story_game.application.world_approval.approve_world_changes import (
    ApproveWorldChangesRequest,
)
from story_game.application.world_approval.build_approve_world_changes import (
    build_approve_world_changes,
)
from story_game.domain import (
    ActorProfile,
    ActorRole,
    EntityKind,
    EntityLink,
    RelationKind,
    StorySequence,
    WorldEntity,
    WorldState,
)
from tests.application.diagnostics_double import FakeDiagnosticsLog
from tests.ids import sid

JORIN, HOST, TRADER, TAVERN, GUILD, CUP, DAGGER, CHEST, COIN = (
    sid(name)
    for name in (
        "jorin", "host", "trader", "tavern", "guild", "cup", "dagger", "chest", "coin",
    )
)

HANDLES = {
    "e1": JORIN,
    "e2": HOST,
    "e3": TRADER,
    "e4": TAVERN,
    "e5": GUILD,
    "e6": CUP,
    "e7": DAGGER,
    "e8": CHEST,
    "e9": COIN,
}
LINK_HANDLES = {
    "l1": sid("l-jorin-tavern"),
    "l2": sid("l-jorin-cup"),
    "l3": sid("l-jorin-dagger"),
    "l4": sid("l-chest-tavern"),
    "l5": sid("l-chest-coin"),
}


def possesses(source: str, target: str) -> CandidateLink:
    return CandidateLink(source, target, RelationKind.POSSESSES)


def located(source: str, target: str) -> CandidateLink:
    return CandidateLink(source, target, RelationKind.LOCATED_IN)


def contains(source: str, target: str) -> CandidateLink:
    return CandidateLink(source, target, RelationKind.CONTAINS)


def new_item(ref: str, label: str, **more) -> CandidateEntity:
    return CandidateEntity(ref, EntityKind.ITEM, label, **more)


def proposal(
    removed: tuple[str, ...] = (), added=(), scene=(), **more
) -> TurnChangeCandidate:
    return TurnChangeCandidate(
        removed_links=tuple(CandidateRemoval(handle) for handle in removed),
        added_links=tuple(added),
        scene=tuple(CandidateSceneReference(ref) for ref in scene),
        **more,
    )


def _entity(entity_id, kind, label, **more) -> WorldEntity:
    if kind is EntityKind.CHARACTER:
        more.setdefault("actor", ActorProfile(ActorRole.NEUTRAL))
    return WorldEntity(id=entity_id, kind=kind, label=label, **more)


def tavern() -> WorldState:
    """Jorin in the tavern with cup and dagger; a chest there holds a coin."""
    return WorldState(
        entities=(
            _entity(JORIN, EntityKind.CHARACTER, "Jorin"),
            _entity(HOST, EntityKind.CHARACTER, "Wirt"),
            _entity(TRADER, EntityKind.CHARACTER, "Händlerin"),
            _entity(TAVERN, EntityKind.LOCATION, "Die Schenke"),
            _entity(GUILD, EntityKind.LOCATION, "Die Gilde"),
            _entity(CUP, EntityKind.ITEM, "Becher"),
            _entity(DAGGER, EntityKind.ITEM, "Dolch"),
            _entity(CHEST, EntityKind.ITEM, "Truhe"),
            _entity(COIN, EntityKind.ITEM, "Münze"),
        ),
        links=(
            EntityLink(sid("l-jorin-tavern"), JORIN, TAVERN, RelationKind.LOCATED_IN),
            EntityLink(sid("l-jorin-cup"), JORIN, CUP, RelationKind.POSSESSES),
            EntityLink(sid("l-jorin-dagger"), JORIN, DAGGER, RelationKind.POSSESSES),
            EntityLink(sid("l-chest-tavern"), CHEST, TAVERN, RelationKind.LOCATED_IN),
            EntityLink(sid("l-chest-coin"), CHEST, COIN, RelationKind.CONTAINS),
        ),
        scene_location_ids=(TAVERN,),
    )


class Run:
    """One approved proposal against a world, and the world after it."""

    def __init__(
        self,
        candidate: TurnChangeCandidate,
        world: WorldState | None = None,
        *,
        sequence: int | None = 3,
        handles=None,
        link_handles=None,
        narration: str = "",
        numbers=None,
        tidying=None,
        fact_handles=None,
        **rules,
    ) -> None:
        self.before = tavern() if world is None else world
        numbers = numbers or count(1)
        self.diagnostics = FakeDiagnosticsLog()
        extra = {"narration": narration} if narration else {}
        if tidying is not None:
            extra["tidying"] = tidying
        if fact_handles is not None:
            extra["fact_handles"] = fact_handles
        self.changes = build_approve_world_changes(
            lambda: sid(f"id-{next(numbers)}"), self.diagnostics, **rules
        ).apply(
            ApproveWorldChangesRequest(
                world=self.before,
                candidate=candidate,
                origin=ProposalOrigin.TURN,
                entity_handles=HANDLES if handles is None else handles,
                link_handles=LINK_HANDLES if link_handles is None else link_handles,
                sequence=None if sequence is None else StorySequence(sequence),
                **extra,
            )
        ).data
        state = self.before
        for item in self.changes.operations:
            state = state.apply_operation(item.operation)
        for operation in (*self.changes.expired, *self.changes.tidied):
            state = state.apply_operation(operation)
        self.after = state

    def named(self, label: str) -> WorldEntity:
        (found,) = [e for e in self.after.entities if e.label == label]
        return found

    def active(self) -> set[str]:
        return {entity.label for entity in self.after.active_entities}

    def whereabouts(self, label: str) -> list[tuple[str, str]]:
        """How the active world places the item: (kind, name of the other end)."""
        item = self.named(label).id
        names = {entity.id: entity.label for entity in self.after.entities}
        found = []
        for link in self.after.active_links:
            if link.kind is RelationKind.LOCATED_IN and link.source_id == item:
                found.append(("located_in", names[link.target_id]))
            elif link.target_id == item and link.kind in (
                RelationKind.POSSESSES,
                RelationKind.CONTAINS,
            ):
                found.append((link.kind.value, names[link.source_id]))
        return found

    @property
    def dropped(self) -> list[tuple]:
        return [(d.area, d.index, d.cause) for d in self.changes.dropped]

    @property
    def cleaned(self) -> list[tuple]:
        return [
            (e.area, e.index, e.cause)
            for e in self.diagnostics.recorded
            if isinstance(e, ProposalItemCleaned)
        ]
