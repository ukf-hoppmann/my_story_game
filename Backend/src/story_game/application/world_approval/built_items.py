"""Collect what the build step could turn into operations, and what it could not."""

from __future__ import annotations

from typing import Callable, Mapping

from story_game.application.diagnostics import DropCause
from story_game.application.world_approval.approval_data import (
    Drop,
    Item,
    ItemKey,
    SceneEntry,
)
from story_game.application.world_approval.references import (
    References,
    UnknownReference,
    UnusableReference,
)
from story_game.application.world_approval.report_cleaned_items import CleanedItem
from story_game.domain import (
    DomainError,
    InvariantCode,
    RelationKind,
    SetSceneLocations,
    StableId,
    StateOperation,
)


class BuiltItems:
    """One proposal item at a time: its operation, else why there is none."""

    def __init__(
        self, references: References, drops: Mapping[ItemKey, Drop]
    ) -> None:
        self.references = references
        self.drops = dict(drops)
        self.items: list[Item] = []
        self.scene: list[SceneEntry] = []
        self.attempts: dict[ItemKey, tuple[StableId, RelationKind, StableId]] = {}
        self.cleaned: list[CleanedItem] = []

    def attempt(
        self, key: ItemKey, source: StableId, kind: RelationKind, target: StableId
    ) -> None:
        """Remember an added link by its ends, so a move or handover can be
        paired even if it fails."""
        self.attempts[key] = (source, kind, target)

    def item(
        self,
        key: ItemKey,
        build: Callable[[], StateOperation | None],
        evidence: str | None,
        *,
        unknown: InvariantCode,
    ) -> None:
        self.references.take_needs()
        try:
            operation = build()
        except UnusableReference as error:
            self.drops[key] = Drop(DropCause.DEPENDENCY, dependency=error.entity)
        except UnknownReference as error:
            self.drops[key] = Drop(
                DropCause.UNKNOWN_REFERENCE, unknown, error.shape, reason=str(error)
            )
        except DomainError as error:
            code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
            self.drops[key] = Drop(DropCause.INVARIANT, code, reason=str(error))
        else:
            # ``None``: nothing of the item is left to apply; it is not dropped.
            if operation is not None:
                self.items.append(
                    Item(key, operation, evidence, self.references.take_needs())
                )

    def scene_item(
        self, key: ItemKey, reference: str, evidence: str | None
    ) -> None:
        self.references.take_needs()
        try:
            location = self.references.entity(reference)
        except UnusableReference as error:
            self.drops[key] = Drop(DropCause.DEPENDENCY, dependency=error.entity)
        except UnknownReference as error:
            self.drops[key] = Drop(
                DropCause.UNKNOWN_REFERENCE,
                InvariantCode.ENTITY_UNKNOWN,
                error.shape,
                reason=str(error),
            )
        else:
            self.scene.append(
                SceneEntry(
                    location,
                    Item(
                        key,
                        SetSceneLocations((location,)),
                        evidence,
                        self.references.take_needs(),
                    ),
                )
            )


__all__ = ["BuiltItems"]
