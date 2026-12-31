"""Find the figure and the fact a proposed knowledge entry names (no model).

For learning and forgetting alike.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import DropCause
from story_game.application.llm import CandidateKnowledge, TurnChangeCandidate
from story_game.application.world_approval.approval_data import Drop, ItemKey
from story_game.application.world_approval.references import (
    References,
    UnknownReference,
    UnusableReference,
    resolve,
)
from story_game.domain import InvariantCode, StableId


@dataclass(frozen=True, slots=True)
class ResolveKnowledgeRequest:
    item: CandidateKnowledge
    candidate: TurnChangeCandidate
    references: References
    fact_handles: Mapping[str, StableId]
    facts: Mapping[int, StableId]
    """Which fact each ``added_facts`` item became (``ApplyChanges``)."""
    drops: Mapping[ItemKey, Drop]
    """What the other changes dropped."""


@dataclass(frozen=True, slots=True)
class ResolvedKnowledge:
    actor_id: StableId
    fact_id: StableId


class ResolveKnowledge:
    """The actor and the fact of an entry, else why there is none."""

    def apply(
        self, request: ResolveKnowledgeRequest
    ) -> Success[ResolvedKnowledge | Drop]:
        item = request.item
        if item.added_fact is not None:
            if item.added_fact >= len(request.candidate.added_facts):
                return Success(
                    Drop(DropCause.UNKNOWN_REFERENCE, InvariantCode.FACT_UNKNOWN)
                )
            fact_id = request.facts.get(item.added_fact)
            if fact_id is None:
                return Success(
                    Drop(
                        DropCause.DEPENDENCY,
                        dependency=("added_facts", item.added_fact),
                    )
                )
        else:
            assert item.fact_handle is not None
            try:
                fact_id = resolve(item.fact_handle, request.fact_handles)
            except UnknownReference as error:
                return Success(
                    Drop(
                        DropCause.UNKNOWN_REFERENCE,
                        InvariantCode.FACT_UNKNOWN,
                        error.shape,
                        reason=str(error),
                    )
                )
        try:
            actor_id = request.references.entity(item.knower_ref)
        except UnusableReference as error:
            return Success(Drop(DropCause.DEPENDENCY, dependency=error.entity))
        except UnknownReference as error:
            return Success(
                Drop(
                    DropCause.UNKNOWN_REFERENCE,
                    InvariantCode.ENTITY_UNKNOWN,
                    error.shape,
                    reason=str(error),
                )
            )
        new_entity = request.references.new_entities.get(actor_id)
        if new_entity is not None and new_entity in request.drops:
            return Success(Drop(DropCause.DEPENDENCY, dependency=new_entity))
        return Success(ResolvedKnowledge(actor_id, fact_id))


__all__ = ["ResolveKnowledge", "ResolveKnowledgeRequest", "ResolvedKnowledge"]
