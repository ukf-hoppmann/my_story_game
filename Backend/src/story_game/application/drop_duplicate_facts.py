"""Find the new facts of a proposal the world already holds.

Two facts are the same when they say the same, ignoring case, blanks and closing
punctuation, about the same subject or with one of them naming none. A new fact
is compared with the active ones and with the new ones kept before it. A fact
the turn ends does not count, and one that lasts only for the scene does not
keep out a permanent one. No model is involved and nothing is written.
"""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.extraction_trace import normalize_quote
from story_game.domain import Fact, FactLifetime, StableId, WorldState


@dataclass(frozen=True, slots=True)
class DropDuplicateFactsRequest:
    """The world, the new facts that would be added and the facts the turn ends."""

    world: WorldState
    added: tuple[Fact, ...]
    """Only facts that would really be added, in the order they are applied."""
    ended: frozenset[StableId] = frozenset()
    """Existing facts the turn removes or lets expire with the scene."""


class DropDuplicateFacts:
    """Name the new facts that repeat one that stays."""

    def apply(self, request: DropDuplicateFactsRequest) -> Success[frozenset[StableId]]:
        standing = [
            fact for fact in request.world.active_facts if fact.id not in request.ended
        ]
        duplicates: set[StableId] = set()
        for new in request.added:
            if any(_repeats(new, other) for other in standing):
                duplicates.add(new.id)
            else:
                standing.append(new)
        return Success(frozenset(duplicates))


def _repeats(new: Fact, other: Fact) -> bool:
    if None not in (new.subject_id, other.subject_id) and new.subject_id != other.subject_id:
        return False
    if other.lifetime is FactLifetime.SCENE and new.lifetime is FactLifetime.PERMANENT:
        return False
    return _statement(new) == _statement(other)


def _statement(fact: Fact) -> str:
    return normalize_quote(fact.statement).rstrip(" .,;:!?…")


__all__ = ["DropDuplicateFacts", "DropDuplicateFactsRequest"]
