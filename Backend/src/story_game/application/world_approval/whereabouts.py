"""What a link says about where something is, shared by the approval steps."""

from __future__ import annotations

from story_game.domain import RelationKind, StableId


def placed_thing(
    kind: RelationKind, source: StableId, target: StableId
) -> StableId | None:
    """What the link places, ``None`` for a link that places nothing.

    ``possesses`` and ``contains`` are about their target, ``located_in`` about
    its source.
    """
    if kind is RelationKind.LOCATED_IN:
        return source
    if kind in (RelationKind.POSSESSES, RelationKind.CONTAINS):
        return target
    return None


__all__ = ["placed_thing"]
