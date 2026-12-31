"""The request and result of the world-change approval and what its steps share."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from story_game.application.diagnostics import DropCause, ProposalOrigin, RefShape
from story_game.application.llm import TurnChangeCandidate
from story_game.application.main_quest.models import MainQuestCandidate
from story_game.application.world_tidying.models import TidyProposal
from story_game.domain import (
    DeactivateEntity,
    DeactivateFact,
    InvariantCode,
    StableId,
    StateOperation,
    StorySequence,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class ApproveWorldChangesRequest:
    """The world to approve against, the candidate and how it names things.

    The handle mappings turn the short handles of a comparison call back into
    stable IDs; at game start there are none, so they stay empty.
    """

    world: WorldState
    candidate: TurnChangeCandidate
    origin: ProposalOrigin
    entity_handles: Mapping[str, StableId] = field(default_factory=dict)
    link_handles: Mapping[str, StableId] = field(default_factory=dict)
    fact_handles: Mapping[str, StableId] = field(default_factory=dict)
    sequence: StorySequence | None = None
    """Number of the turn the changes belong to; stamps a deactivation. Without
    one (game start) a deactivation is dropped and no scene fact expires."""
    main_quest: MainQuestCandidate | None = None
    """What the main-quest calls propose; needs ``sequence``."""
    tidying: TidyProposal | None = None
    """What the tidying call names; needs ``sequence``."""
    narration: str = ""
    """The text the candidate was extracted from; story text, never logged.
    Without it nothing is checked against it."""


@dataclass(frozen=True, slots=True)
class ApprovedOperation:
    """One approved operation together with the quote the model offered for it."""

    operation: StateOperation
    evidence: str | None


@dataclass(frozen=True, slots=True)
class DroppedItem:
    """One proposal item that was left out, and why (free of model text)."""

    area: str
    index: int
    cause: DropCause
    code: InvariantCode | None = None


@dataclass(frozen=True, slots=True)
class ApprovedWorldChanges:
    """What may be applied, in application order, and what was dropped."""

    operations: tuple[ApprovedOperation, ...]
    dropped: tuple[DroppedItem, ...] = ()
    expired: tuple[DeactivateFact | DeactivateEntity, ...] = ()
    """Scene facts and left items the change of scene ends, to be applied after
    ``operations``.
    They are no items of the proposal and are not counted as such."""
    tidied: tuple[DeactivateFact | DeactivateEntity, ...] = ()
    """Facts and items the tidying removes, to be applied after ``expired``."""


ItemKey = tuple[str, int]
"""Area and position of one proposal item, e.g. ``("added_links", 2)``."""

AREAS = (
    "new_entities",
    "entity_updates",
    "removed_links",
    "added_links",
    "removed_facts",
    "added_facts",
    "deactivated_entities",
    "scene",
    "knowledge",
    "forgotten_knowledge",
)


@dataclass(slots=True)
class Drop:
    """Why one proposal item was left out (text-free except ``reason``)."""

    cause: DropCause
    code: InvariantCode | None = None
    ref_shape: RefShape | None = None
    dependency: ItemKey | None = None
    reason: str | None = None
    """Domain or user-facing text; goes to the content log only."""


@dataclass(frozen=True, slots=True)
class Item:
    """One proposal item that could be turned into a state operation."""

    key: ItemKey
    operation: StateOperation
    evidence: str | None
    needs: tuple[StableId, ...] = ()
    """IDs of new entities of this proposal the operation refers to."""


@dataclass(frozen=True, slots=True)
class Unit:
    """Items that are approved or dropped together, in application order."""

    items: tuple[Item, ...]
    replaced: tuple[StateOperation, ...] = ()
    """Removals of old links the items replace; no items of the proposal, they
    hold and fall with the unit and are applied before it."""


@dataclass(frozen=True, slots=True)
class SceneEntry:
    """One scene reference that resolves to a location."""

    location_id: StableId
    item: Item


__all__ = [
    "AREAS",
    "ApproveWorldChangesRequest",
    "ApprovedOperation",
    "ApprovedWorldChanges",
    "Drop",
    "DroppedItem",
    "Item",
    "ItemKey",
    "SceneEntry",
    "Unit",
]
