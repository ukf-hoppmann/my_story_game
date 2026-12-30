"""Which visibility level a fact gets (no model)."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.domain import StableId, Visibility


@dataclass(frozen=True, slots=True)
class DeriveFactVisibilityRequest:
    secret: bool
    knowers: tuple[StableId, ...]
    """Everyone who knows the fact, the first to learn it first."""
    players: frozenset[StableId]
    """The player characters."""


class DeriveFactVisibility:
    """A fact that is not secret is public. A secret one is known to the players
    when one of them knows it, else to the first actor who knew it, else only to
    the director."""

    def apply(self, request: DeriveFactVisibilityRequest) -> Success[Visibility]:
        if not request.secret:
            return Success(Visibility.public())
        if not request.players.isdisjoint(request.knowers):
            return Success(Visibility.player_known())
        if request.knowers:
            return Success(Visibility.actor_known(request.knowers[0]))
        return Success(Visibility.director_only())


__all__ = ["DeriveFactVisibility", "DeriveFactVisibilityRequest"]
