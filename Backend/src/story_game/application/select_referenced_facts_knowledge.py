"""Add the facts and knowledge that belong to the entities already selected."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import OperationResult, Success
from story_game.application.story_turn_context_errors import ContextSelectionError
from story_game.application.story_turn_context_models import (
    EntityCandidate,
    ReferencedData,
)
from story_game.domain import WorldState


@dataclass(frozen=True, slots=True)
class SelectReferencedFactsKnowledgeRequest:
    world: WorldState
    selected: tuple[EntityCandidate, ...]


class SelectReferencedFactsKnowledge:
    """Collect the facts and actor knowledge tied to the selected entities.

    Visibility is deliberately not a filter here. A ``director_only`` fact is
    selected like any other, because the model has to be able to steer towards
    something the player does not know yet. Deciding what the prose may reveal
    is a prompting concern, and hiding it from a UI is a separate read path.
    """

    def apply(
        self, request: SelectReferencedFactsKnowledgeRequest
    ) -> OperationResult[ReferencedData, ContextSelectionError]:
        world = request.world
        selected_ids = {candidate.entity_id for candidate in request.selected}

        facts = tuple(
            fact
            for fact in world.active_facts
            if fact.subject_id is None or fact.subject_id in selected_ids
        )
        fact_ids = {fact.id for fact in facts}
        knowledge = tuple(
            entry
            for entry in world.active_knowledge
            if entry.actor_id in selected_ids and entry.fact_id in fact_ids
        )
        return Success(ReferencedData(facts=facts, knowledge=knowledge))
