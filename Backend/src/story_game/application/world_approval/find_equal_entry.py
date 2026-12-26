"""Find an active fact or link equal to one that is about to be added (no model).

Only equal content counts: similar facts stay, because a search for similar
ones would hit different things as well.
"""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.comparison_key import comparison_key
from story_game.application.contracts import Success
from story_game.domain import (
    AddFact,
    AddLink,
    Fact,
    FactLifetime,
    RelationKind,
    StableId,
    StateOperation,
    WorldState,
)


@dataclass(frozen=True, slots=True)
class FindEqualEntryRequest:
    world: WorldState
    """What holds at this point: removals applied, earlier additions included."""
    operation: StateOperation


class FindEqualEntry:
    """The ID of the equal entry, else ``None``.

    Facts are equal with the same text (without case and punctuation) about the
    same subject, or when one of them names none; a permanent one is not equal
    to one that holds only for the scene, so what outlasts the scene can still
    be stored. Links are equal with the same ends and kind; ``related_to`` also
    needs the same description. Other operations have no equal.
    """

    def apply(self, request: FindEqualEntryRequest) -> Success[StableId | None]:
        operation = request.operation
        if isinstance(operation, AddFact):
            fact = operation.fact
            key = comparison_key(fact.statement)
            equal = [
                other
                for other in request.world.active_facts
                if _covers(other, fact) and comparison_key(other.statement) == key
            ]
            # The one that lasts longest, so that a scene fact next to its
            # permanent successor still ends with the scene.
            equal.sort(key=lambda other: other.lifetime is FactLifetime.SCENE)
            return Success(equal[0].id if equal else None)
        if isinstance(operation, AddLink):
            link = operation.link
            return Success(
                next(
                    (
                        other.id
                        for other in request.world.active_links
                        if (other.source_id, other.target_id, other.kind)
                        == (link.source_id, link.target_id, link.kind)
                        and (
                            link.kind is not RelationKind.RELATED_TO
                            or comparison_key(other.description)
                            == comparison_key(link.description)
                        )
                    ),
                    None,
                )
            )
        return Success(None)


def _covers(other: Fact, fact: Fact) -> bool:
    """Whether ``other`` is about the same and holds at least as long."""
    if other.lifetime is FactLifetime.SCENE and fact.lifetime is not FactLifetime.SCENE:
        return False
    return (
        other.subject_id == fact.subject_id
        or other.subject_id is None
        or fact.subject_id is None
    )


__all__ = ["FindEqualEntry", "FindEqualEntryRequest"]
