"""The global summary setting and the window the policy answers with."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from story_game.application.llm import SummarizedTurn
from story_game.domain import StorySequence

MIN_INTERVAL = 1
MAX_INTERVAL = 20
"""The range an admin may choose."""

MAX_WINDOW_TURNS = 20
"""The most turns one summary call condenses."""


@dataclass(frozen=True, slots=True)
class StorySummarySetting:
    """Summarize after every ``interval`` turns, for all games.

    Without a stored value the interval of ``app.toml`` is in force;
    ``updated_at`` and ``updated_by`` are then ``None``.
    """

    interval: int
    updated_at: datetime | None = None
    updated_by: str | None = None


@dataclass(frozen=True, slots=True)
class SummaryWindow:
    """The turns one new summary segment covers, in order."""

    from_sequence: StorySequence
    through_sequence: StorySequence
    turns: tuple[SummarizedTurn, ...]


__all__ = [
    "MAX_INTERVAL",
    "MAX_WINDOW_TURNS",
    "MIN_INTERVAL",
    "StorySummarySetting",
    "SummaryWindow",
]
