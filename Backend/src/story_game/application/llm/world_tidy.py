"""Provider-independent contract of the tidying call (llm-integration §6e)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ObsoleteReason(StrEnum):
    """Why an entry no longer matters; the values are what the model writes."""

    DONE = "erledigt"
    OUTDATED = "ueberholt"
    IRRELEVANT = "belanglos"


@dataclass(frozen=True, slots=True)
class ObsoleteEntry:
    """One entry the model says no longer matters; a candidate."""

    handle: str
    reason: ObsoleteReason


__all__ = ["ObsoleteEntry", "ObsoleteReason"]
