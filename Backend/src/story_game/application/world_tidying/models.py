"""What tidying offers the model and what it proposes; nothing is canonical yet."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from story_game.application.llm import ObsoleteEntry
from story_game.domain import Fact, StableId, WorldEntity

FACT_GRACE_TURNS = 10
ITEM_GRACE_TURNS = 5
MAX_TIDIED_FACTS = 5
"""How many facts one pass removes at most."""
MAX_TIDIED_ITEMS = 3


@dataclass(frozen=True, slots=True)
class TidyCandidates:
    """The entries the model may name."""

    facts: tuple[Fact, ...] = ()
    items: tuple[WorldEntity, ...] = ()

    @property
    def is_empty(self) -> bool:
        return not self.facts and not self.items


@dataclass(frozen=True, slots=True)
class TidyProposal:
    """The untrusted answer of one tidying call."""

    entries: tuple[ObsoleteEntry, ...]
    handles: Mapping[str, StableId]
    """What each handle of the call stands for; only what was offered."""


__all__ = [
    "FACT_GRACE_TURNS",
    "ITEM_GRACE_TURNS",
    "MAX_TIDIED_FACTS",
    "MAX_TIDIED_ITEMS",
    "TidyCandidates",
    "TidyProposal",
]
