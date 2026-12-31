"""Join the results of a split turn extraction into one candidate (no model)."""

from __future__ import annotations

from dataclasses import dataclass, replace

from story_game.application.contracts import Success
from story_game.application.llm import PART_AREAS, ExtractionPart, TurnChangeCandidate

_UNRESOLVED = "?"


@dataclass(frozen=True, slots=True)
class PartCandidate:
    """What one call answered, and which parts it was asked for."""

    parts: tuple[ExtractionPart, ...]
    candidate: TurnChangeCandidate


@dataclass(frozen=True, slots=True)
class MergeExtractionPartsRequest:
    results: tuple[PartCandidate, ...]
    entity_handles: frozenset[str]


class MergeExtractionParts:
    """Take every area from the call that owns it and resolve new-entity names.

    A call without the entities part cannot know the local references of the
    new entities, so it names them. Exactly one match of label or alias becomes
    the local reference; anything else stays unresolvable and the approval
    drops that item.
    """

    def apply(
        self, request: MergeExtractionPartsRequest
    ) -> Success[TurnChangeCandidate]:
        new_entities = tuple(
            entity
            for result in request.results
            if ExtractionPart.ENTITIES in result.parts
            for entity in result.candidate.new_entities
        )
        names: dict[str, set[str]] = {}
        for entity in new_entities:
            for name in (entity.label, *entity.aliases):
                names.setdefault(name.strip().casefold(), set()).add(entity.local_ref)
        local_refs = {entity.local_ref for entity in new_entities}

        def resolve(reference: str) -> str:
            if reference in request.entity_handles:
                return reference
            found = names.get(reference.strip().casefold(), set())
            if len(found) == 1:
                return next(iter(found))
            # A guessed local reference must not hit another call's entity.
            return _UNRESOLVED + reference if reference in local_refs else reference

        areas: dict[str, tuple] = {}
        for result in request.results:
            candidate = result.candidate
            if ExtractionPart.ENTITIES not in result.parts:
                candidate = _with_resolved_references(candidate, resolve)
            for part in result.parts:
                for area in PART_AREAS[part]:
                    areas[area] = getattr(candidate, area)
        return Success(TurnChangeCandidate(**areas))


def _with_resolved_references(candidate, resolve) -> TurnChangeCandidate:
    return replace(
        candidate,
        added_links=tuple(
            replace(
                link,
                source_ref=resolve(link.source_ref),
                target_ref=resolve(link.target_ref),
            )
            for link in candidate.added_links
        ),
        added_facts=tuple(
            fact
            if fact.subject_ref is None
            else replace(fact, subject_ref=resolve(fact.subject_ref))
            for fact in candidate.added_facts
        ),
        knowledge=tuple(
            replace(entry, knower_ref=resolve(entry.knower_ref))
            for entry in candidate.knowledge
        ),
        forgotten_knowledge=tuple(
            replace(entry, knower_ref=resolve(entry.knower_ref))
            for entry in candidate.forgotten_knowledge
        ),
    )


__all__ = ["MergeExtractionParts", "MergeExtractionPartsRequest", "PartCandidate"]
