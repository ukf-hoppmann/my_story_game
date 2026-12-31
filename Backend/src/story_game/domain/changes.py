"""Application-approved operations accepted by the canonical world state."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

from .character_profile import CharacterProfile
from .value_objects import InactiveReason, StableId, StateRevision, StorySequence, Visibility
from .world import EntityLink, Fact, Goal, KnowledgeEntry, WorldEntity


@dataclass(frozen=True, slots=True)
class CreateEntity:
    entity: WorldEntity


@dataclass(frozen=True, slots=True)
class UpdateEntity:
    entity: WorldEntity


@dataclass(frozen=True, slots=True)
class EditCharacter:
    """The user's own edit of a character, never part of a turn.

    Unlike ``UpdateEntity`` it may change and empty filled profile fields and
    change a settled name.
    """

    entity_id: StableId
    description: str
    profile: CharacterProfile
    name: str | None = None
    """The new label; ``None`` keeps it."""
    aliases: tuple[str, ...] | None = None
    """All aliases from now on; ``None`` keeps them."""


@dataclass(frozen=True, slots=True)
class AddLink:
    link: EntityLink


@dataclass(frozen=True, slots=True)
class RemoveLink:
    link_id: StableId


@dataclass(frozen=True, slots=True)
class AddFact:
    fact: Fact


@dataclass(frozen=True, slots=True)
class RemoveFact:
    """Retire a statement the story has made untrue.

    Without this facts could only ever accumulate, so a door unlocked during
    play would keep contradicting every later prompt.
    """

    fact_id: StableId


@dataclass(frozen=True, slots=True)
class DeactivateFact:
    """Keep a statement as history: still true, but no longer relevant.

    Distinct from ``RemoveFact``, which retires a statement the story made
    untrue. An inactive fact stays in the world and leaves every prompt input.
    """

    fact_id: StableId
    inactive_at: StorySequence


@dataclass(frozen=True, slots=True)
class ReactivateFact:
    fact_id: StableId
    active_since: StorySequence | None = None


@dataclass(frozen=True, slots=True)
class DeactivateEntity:
    """Keep an entity as history, e.g. a consumed or destroyed item.

    Links, facts and knowledge hanging on it stay unchanged and are hidden
    through the active views of the world.
    """

    entity_id: StableId
    inactive_at: StorySequence
    reason: InactiveReason | None = None


@dataclass(frozen=True, slots=True)
class ReactivateEntity:
    entity_id: StableId
    active_since: StorySequence | None = None


@dataclass(frozen=True, slots=True)
class SetFactVisibility:
    """Change who a fact is meant for; the statement stays."""

    fact_id: StableId
    visibility: Visibility


@dataclass(frozen=True, slots=True)
class SetSceneLocations:
    """Move where the narration looks, most relevant location first.

    Distinct from a location link: that records where an entity is, this where
    the story is being told. An empty tuple clears the scene.
    """

    location_ids: tuple[StableId, ...] = ()


@dataclass(frozen=True, slots=True)
class GrantKnowledge:
    entry: KnowledgeEntry


@dataclass(frozen=True, slots=True)
class ForgetKnowledge:
    """A figure no longer knows a fact; the fact and the entry stay."""

    actor_id: StableId
    fact_id: StableId
    at: StorySequence


@dataclass(frozen=True, slots=True)
class AddGoal:
    goal: Goal


@dataclass(frozen=True, slots=True)
class UpdateGoal:
    goal: Goal


StateOperation: TypeAlias = (
    CreateEntity
    | UpdateEntity
    | EditCharacter
    | AddLink
    | RemoveLink
    | AddFact
    | RemoveFact
    | DeactivateFact
    | ReactivateFact
    | DeactivateEntity
    | ReactivateEntity
    | SetFactVisibility
    | GrantKnowledge
    | ForgetKnowledge
    | AddGoal
    | UpdateGoal
    | SetSceneLocations
)


@dataclass(frozen=True, slots=True)
class ApprovedChangeSet:
    """Revision-bound world operations approved outside the Domain layer."""

    proposal_id: StableId
    base_revision: StateRevision
    changes: tuple[StateOperation, ...] = ()
