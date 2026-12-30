"""Find the place a game starts at when the scene only names it (no model).

The extraction of the opening sometimes puts a place into the scene by its name,
or does not list it as an entity at all. Without a place there is nowhere an
item could lie.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from story_game.application.contracts import Success
from story_game.application.diagnostics import RefShape, ref_shape
from story_game.application.extraction_trace import normalize_name
from story_game.application.llm import (
    CandidateEntity,
    CandidateSceneReference,
    TurnChangeCandidate,
)
from story_game.domain import EntityKind

_SHORTEST_NAME = 3


@dataclass(frozen=True, slots=True)
class ResolveStartSceneRequest:
    candidate: TurnChangeCandidate


class ResolveStartScene:
    """Let every scene reference lead to its place, or make the first one up.

    A reference also matches the label or an alias of a proposed location. When
    none leads to a location then, the first reference that names nothing
    proposed and has the form of a name becomes a location with that name.
    """

    def apply(
        self, request: ResolveStartSceneRequest
    ) -> Success[TurnChangeCandidate]:
        candidate = request.candidate
        references = {
            normalize_name(item.local_ref): item for item in candidate.new_entities
        }
        places: dict[str, str] = {}
        named: set[str] = set()
        for item in candidate.new_entities:
            for name in (item.label, *item.aliases):
                named.add(normalize_name(name))
                if item.kind is EntityKind.LOCATION:
                    places.setdefault(normalize_name(name), item.local_ref)

        scene = tuple(
            item.reference
            if normalize_name(item.reference) in references
            else places.get(normalize_name(item.reference), item.reference)
            for item in candidate.scene
        )
        entities = candidate.new_entities
        leads = any(
            (found := references.get(normalize_name(ref))) is not None
            and found.kind is EntityKind.LOCATION
            for ref in scene
        )
        if not leads:
            unknown = next(
                (
                    ref.strip()
                    for ref in scene
                    if normalize_name(ref) not in references
                    and normalize_name(ref) not in named
                    and _is_name(ref.strip())
                ),
                None,
            )
            if unknown is not None:
                entities = (
                    *entities,
                    CandidateEntity(unknown, EntityKind.LOCATION, unknown),
                )
        return Success(
            replace(
                candidate,
                new_entities=entities,
                scene=tuple(
                    replace(item, reference=reference)
                    for item, reference in zip(candidate.scene, scene)
                ),
            )
        )


def _is_name(reference: str) -> bool:
    return (
        ref_shape(reference) not in (RefShape.HANDLE, RefShape.LOCAL)
        and "_" not in reference
        and sum(char.isalpha() for char in reference) >= _SHORTEST_NAME
    )


__all__ = ["ResolveStartScene", "ResolveStartSceneRequest"]
