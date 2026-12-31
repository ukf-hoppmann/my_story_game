"""Approve who learns and who forgets which fact, and derive the visibility of
secret ones.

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
from story_game.application.world_approval.references import References
from story_game.application.world_approval.resolve_knowledge import (
    ResolvedKnowledge,
    ResolveKnowledge,
    ResolveKnowledgeRequest,
)
from story_game.domain import (
    ActorRole,
    DomainError,
    ForgetKnowledge,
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
    """Grant and forget what holds entry by entry, then set the visibility of
    the secret facts concerned.

    A figure that both learns and forgets a fact does neither. A new fact is
    secret when the proposal says so; an existing one when it is not public. A
    public fact stays public. The visibility of a secret fact is derived again
    from those who still know it.
    """

    def __init__(
        self,
        resolve_knowledge: ResolveKnowledge,
        derive_visibility: DeriveFactVisibility,
    ) -> None:
        self._resolve_knowledge = resolve_knowledge
        self._derive_visibility = derive_visibility

    def apply(self, request: ApproveKnowledgeRequest) -> Success[ApprovedKnowledge]:
        world = request.world
        turn = request.sequence or _OPENING
        operations: list[ApprovedOperation] = []
        drops: dict[ItemKey, Drop] = {}
        evidence: dict[StableId, str | None] = {}
        learned = self._resolved(request, request.candidate.knowledge)
        forgotten = self._resolved(request, request.candidate.forgotten_knowledge)
        conflicts = _pairs(learned) & _pairs(forgotten)
        for area, entries in (
            ("knowledge", learned),
            ("forgotten_knowledge", forgotten),
        ):
            for index, (item, found) in enumerate(entries):
                key = (area, index)
                if isinstance(found, Drop):
                    drops[key] = found
                    continue
                if found in conflicts:
                    drops[key] = Drop(DropCause.CONFLICT)
                    continue
                operation: GrantKnowledge | ForgetKnowledge
                if area == "forgotten_knowledge":
                    operation = ForgetKnowledge(found.actor_id, found.fact_id, turn)
                elif _knows(world, found):
                    drops[key] = Drop(DropCause.DUPLICATE)
                    continue
                else:
                    operation = GrantKnowledge(
                        KnowledgeEntry(found.actor_id, found.fact_id, turn)
                    )
                try:
                    world = world.apply_operation(operation)
                except DomainError as error:
                    code = getattr(error, "code", InvariantCode.UNCLASSIFIED)
                    drops[key] = Drop(DropCause.INVARIANT, code, reason=str(error))
                    continue
                quote = item.evidence or _quote_of_fact(request.candidate, item)
                operations.append(ApprovedOperation(operation, quote))
                evidence[found.fact_id] = quote
        operations += self._visibilities(request, world, evidence)
        return Success(ApprovedKnowledge(tuple(operations), drops))

    def _resolved(
        self,
        request: ApproveKnowledgeRequest,
        items: tuple[CandidateKnowledge, ...],
    ) -> list[tuple[CandidateKnowledge, ResolvedKnowledge | Drop]]:
        return [
            (
                item,
                self._resolve_knowledge.apply(
                    ResolveKnowledgeRequest(
                        item,
                        request.candidate,
                        request.references,
                        request.fact_handles,
                        request.facts,
                        request.drops,
                    )
                ).data,
            )
            for item in items
        ]

    def _visibilities(
        self,
        request: ApproveKnowledgeRequest,
        world: WorldState,
        changed: Mapping[StableId, str | None],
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
                fact.id in changed and fact.visibility != Visibility.public()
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
                        changed.get(fact.id) or new_secrets.get(fact.id),
                    )
                )
        return operations


def _pairs(
    entries: list[tuple[CandidateKnowledge, ResolvedKnowledge | Drop]],
) -> set[ResolvedKnowledge]:
    return {found for _, found in entries if isinstance(found, ResolvedKnowledge)}


def _knows(world: WorldState, found: ResolvedKnowledge) -> bool:
    return any(
        entry.actor_id == found.actor_id
        and entry.fact_id == found.fact_id
        and entry.forgotten_at is None
        for entry in world.knowledge
    )


def _quote_of_fact(
    candidate: TurnChangeCandidate, item: CandidateKnowledge
) -> str | None:
    if item.added_fact is None:
        return None
    return candidate.added_facts[item.added_fact].evidence


__all__ = ["ApproveKnowledge", "ApproveKnowledgeRequest", "ApprovedKnowledge"]
