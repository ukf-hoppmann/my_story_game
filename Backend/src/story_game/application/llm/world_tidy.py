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


@dataclass(frozen=True, slots=True)
class WorldTidyRequest:
    """The older entries and what happened lately; never the player's input.

    Every entry is a rendered line that starts with its handle.
    """

    system_prompts: tuple[str, ...]
    language: str
    facts: tuple[str, ...]
    items: tuple[str, ...]
    main_quest: str
    """Empty without an open one."""
    summaries: tuple[str, ...]
    narrations: tuple[str, ...]
    """Since the latest summary, the new one last."""

    def __post_init__(self) -> None:
        if not any(prompt.strip() for prompt in self.system_prompts):
            raise ValueError("Mindestens ein Systemprompt ist erforderlich")
        if not (self.facts or self.items):
            raise ValueError("Zum Aufräumen braucht es mindestens einen Eintrag")
        if not self.narrations:
            raise ValueError("Zum Aufräumen braucht es eine Erzählung")


@dataclass(frozen=True, slots=True)
class WorldTidyVerdict:
    """What the model says no longer matters; a candidate (llm-integration §6)."""

    obsolete: tuple[ObsoleteEntry, ...] = ()


__all__ = [
    "ObsoleteEntry",
    "ObsoleteReason",
    "WorldTidyRequest",
    "WorldTidyVerdict",
]
