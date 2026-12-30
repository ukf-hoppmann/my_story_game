"""Select the entries the tidying call may be asked about (no model)."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.resolve_mentioned_entities import (
    ResolveMentionedEntities,
    ResolveMentionedEntitiesRequest,
)
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.world_tidying.models import (
    FACT_GRACE_TURNS,
    ITEM_GRACE_TURNS,
    TidyCandidates,
)
from story_game.domain import (
    EntityKind,
    FactLifetime,
    RelationKind,
    StorySequence,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class SelectTidyCandidatesRequest:
    world: WorldState
    """The world before the turn."""
    sequence: StorySequence
    """The number of the turn being played."""
    narration: str
    """Its new narration."""


class SelectTidyCandidates:
    """The permanent facts and the items past their grace period.

    An entry without a number counts as old. Scene facts expire on their own;
    an item the new narration names or that still holds something is left out.
    """

    def __init__(self, resolve_mentioned: ResolveMentionedEntities) -> None:
        self._resolve_mentioned = resolve_mentioned

    def apply(
        self, request: SelectTidyCandidatesRequest
    ) -> OperationResult[TidyCandidates, ContextSelectionError]:
        world = request.world
        mentioned = self._resolve_mentioned.apply(
            ResolveMentionedEntitiesRequest(world, None, request.narration)
        )
        if isinstance(mentioned, Failure):
            return mentioned
        named = {candidate.entity_id for candidate in mentioned.data}
        holding = {
            link.source_id
            for link in world.active_links
            if link.kind is RelationKind.CONTAINS
        }
        now = request.sequence.value

        def old(since: StorySequence | None, grace: int) -> bool:
            return since is None or now - since.value >= grace

        return Success(
            TidyCandidates(
                tuple(
                    fact
                    for fact in world.active_facts
                    if fact.lifetime is FactLifetime.PERMANENT
                    and old(fact.active_since, FACT_GRACE_TURNS)
                ),
                tuple(
                    entity
                    for entity in world.active_entities
                    if entity.kind is EntityKind.ITEM
                    and entity.id not in named
                    and entity.id not in holding
                    and old(entity.active_since, ITEM_GRACE_TURNS)
                ),
            )
        )


__all__ = ["SelectTidyCandidates", "SelectTidyCandidatesRequest"]
