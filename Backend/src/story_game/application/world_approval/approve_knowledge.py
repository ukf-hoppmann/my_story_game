"""Approve who knows which fact, and derive the visibility of secret ones.

A step of the world-change approval after the other changes (``story-turn``
rule 4, "Knowledge"). Nothing here writes state.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.diagnostics import DropCause
from story_game.application.llm import CandidateKnowledge, TurnChangeCandidate
from story_game.application.world_approval.approval_data import (
    ApprovedOperation,
    Drop,
    ItemKey,
)
from story_game.application.world_approval.derive_fact_visibility import (
    DeriveFactVisibility,
    DeriveFactVisibilityRequest,
)
from story_game.application.world_approval.references import (
    References,
    UnknownReference,
    UnusableReference,
    resolve,
)
from story_game.domain import (
    ActorRole,
    DomainError,
    GrantKnowledge,
    InvariantCode,
    KnowledgeEntry,
    SetFactVisibility,
    StableId,
    StorySequence,
    Visibility,
    WorldState,
)

_OPENING = StorySequence(1)
"""Turns count from 1, so knowledge from the opening counts from there."""


@dataclass(frozen=True, slots=True)
class ApproveKnowledgeRequest:
    world: WorldState
    """The world after the other changes."""
    candidate: TurnChangeCandidate
    references: References
    fact_handles: Mapping[str, StableId]
    facts: Mapping[int, StableId]
    """Which fact each ``added_facts`` item became (``ApplyChanges``)."""
    drops: Mapping[ItemKey, Drop]
    """What the other changes dropped."""
    sequence: StorySequence | None = None
    """Number of the turn; ``None`` at game start."""


@dataclass(frozen=True, slots=True)
class ApprovedKnowledge:
    operations: tuple[ApprovedOperation, ...]
    drops: Mapping[ItemKey, Drop]
    """The entries left out; each falls alone."""


class ApproveKnowledge:
    """Grant what holds entry by entry, then set the visibility of secret facts.

    A new fact is secret when the proposal says so; an existing one when it is
    not public. A public fact stays public. The visibility of a secret fact is
    derived again when someone learns it.
    """

    def __init__(self, derive_visibility: DeriveFactVisibility) -> None:
        self._derive_visibility = derive_visibility

    def apply(self, request: ApproveKnowledgeRequest) -> Success[ApprovedKnowledge]:
        world = request.world
        learned_at = request.sequence or _OPENING
        operations: list[ApprovedOperation] = []
        drops: dict[ItemKey, Drop] = {}
        evidence: dict[StableId, str | None] = {}
        for index, item in enumerate(request.candidate.knowledge):
            key = ("knowledge", index)
            found = self._resolve(request, world, item)
            if isinstance(found, Drop):
                drops[key] = found
                continue
            actor_id, fact_id = found
            if any(
                entry.actor_id == actor_id and entry.fact_id == fact_id
                for entry in world.knowledge
            ):
                drops[key] = Drop(DropCause.DUPLICATE)
                continue
            operation = GrantKnowledge(KnowledgeEntry(actor_id, fact_id, learned_at))
            try:
                world = world.apply_operation(operation)
            except DomainError as error:
                code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
                drops[key] = Drop(DropCause.INVARIANT, code, reason=str(error))
                continue
            quote = item.evidence or _quote_of_fact(request.candidate, item)
            operations.append(ApprovedOperation(operation, quote))
            evidence[fact_id] = quote
        operations += self._visibilities(request, world, evidence)
        return Success(ApprovedKnowledge(tuple(operations), drops))

    def _resolve(
        self,
        request: ApproveKnowledgeRequest,
        world: WorldState,
        item: CandidateKnowledge,
    ) -> tuple[StableId, StableId] | Drop:
        """The actor and the fact of an entry, else why there is none."""
        if item.added_fact is not None:
            if item.added_fact >= len(request.candidate.added_facts):
                return Drop(DropCause.UNKNOWN_REFERENCE, InvariantCode.FACT_UNKNOWN)
            fact_id = request.facts.get(item.added_fact)
            if fact_id is None:
                return Drop(
                    DropCause.DEPENDENCY,
                    dependency=("added_facts", item.added_fact),
                )
        else:
            assert item.fact_handle is not None
            try:
                fact_id = resolve(item.fact_handle, request.fact_handles)
            except UnknownReference as error:
                return Drop(
                    DropCause.UNKNOWN_REFERENCE,
                    InvariantCode.FACT_UNKNOWN,
                    error.shape,
                    reason=str(error),
                )
        try:
            actor_id = request.references.entity(item.knower_ref)
        except UnusableReference as error:
            return Drop(DropCause.DEPENDENCY, dependency=error.entity)
        except UnknownReference as error:
            return Drop(
                DropCause.UNKNOWN_REFERENCE,
                InvariantCode.ENTITY_UNKNOWN,
                error.shape,
                reason=str(error),
            )
        new_entity = request.references.new_entities.get(actor_id)
        if new_entity is not None and new_entity in request.drops:
            return Drop(DropCause.DEPENDENCY, dependency=new_entity)
        return actor_id, fact_id

    def _visibilities(
        self,
        request: ApproveKnowledgeRequest,
        world: WorldState,
        learned: Mapping[StableId, str | None],
    ) -> list[ApprovedOperation]:
        new_secrets = {
            request.facts[index]: item.evidence
            for index, item in enumerate(request.candidate.added_facts)
            if item.secret
            and index in request.facts
            and ("added_facts", index) not in request.drops
        }
        players = frozenset(
            entity.id
            for entity in world.entities
            if entity.actor is not None and entity.actor.role is ActorRole.PLAYER
        )
        operations: list[ApprovedOperation] = []
        for fact in world.facts:
            secret = fact.id in new_secrets or (
                fact.id in learned and fact.visibility != Visibility.public()
            )
            if not secret:
                continue
            visibility = self._derive_visibility.apply(
                DeriveFactVisibilityRequest(
                    True,
                    tuple(
                        entry.actor_id
                        for entry in world.knowledge
                        if entry.fact_id == fact.id and entry.forgotten_at is None
                    ),
                    players,
                )
            ).data
            if visibility != fact.visibility:
                operations.append(
                    ApprovedOperation(
                        SetFactVisibility(fact.id, visibility),
                        learned.get(fact.id) or new_secrets.get(fact.id),
                    )
                )
        return operations


def _quote_of_fact(
    candidate: TurnChangeCandidate, item: CandidateKnowledge
) -> str | None:
    if item.added_fact is None:
        return None
    return candidate.added_facts[item.added_fact].evidence


__all__ = ["ApproveKnowledge", "ApproveKnowledgeRequest", "ApprovedKnowledge"]
