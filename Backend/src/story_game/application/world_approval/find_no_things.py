"""Find proposed items the model itself calls no thing of their own (no model)."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.application.llm import TurnChangeCandidate


@dataclass(frozen=True, slots=True)
class FindNoThingsRequest:
    candidate: TurnChangeCandidate
    skipped: frozenset[int] = frozenset()
    """Positions in ``new_entities`` that are left out already, e.g. redirected."""


class FindNoThings:
    """The positions in ``new_entities`` of parts, effects, gestures and scenery.

    A position that is left out already is not named again, so an item that is
    redirected to an existing entity keeps its redirect.
    """

    def apply(self, request: FindNoThingsRequest) -> Success[frozenset[int]]:
        return Success(
            frozenset(
                index
                for index, item in enumerate(request.candidate.new_entities)
                if item.is_no_thing and index not in request.skipped
            )
        )


__all__ = ["FindNoThings", "FindNoThingsRequest"]
