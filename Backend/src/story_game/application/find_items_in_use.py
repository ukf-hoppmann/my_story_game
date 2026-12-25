"""Find what a proposal still uses, so that it is not retired in the same turn.

An entity counts as used when an update of the proposal names it or an added
link ends at it, whether or not that item is approved later: a lamp the turn
reports as flickering has not been used up. A removed link does not count. No
model is involved and nothing is written.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.contracts import Success
from story_game.application.llm import TurnChangeCandidate
from story_game.domain import StableId


@dataclass(frozen=True, slots=True)
class FindItemsInUseRequest:
    candidate: TurnChangeCandidate
    entity_ids: Mapping[str, StableId]
    """The ID every usable reference stands for, duplicates already redirected."""


class FindItemsInUse:
    """Name the entities an update or an added link of the proposal refers to."""

    def apply(self, request: FindItemsInUseRequest) -> Success[frozenset[StableId]]:
        candidate = request.candidate
        references = [update.handle for update in candidate.entity_updates]
        for link in candidate.added_links:
            references += [link.source_ref, link.target_ref]
        return Success(
            frozenset(
                request.entity_ids[reference]
                for reference in references
                if reference in request.entity_ids
            )
        )


__all__ = ["FindItemsInUse", "FindItemsInUseRequest"]
