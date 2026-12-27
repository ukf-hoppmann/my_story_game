"""What the main-quest call of a turn proposes; nothing of it is canonical yet."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.llm import MainQuestOutcome
from story_game.domain import StableId


@dataclass(frozen=True, slots=True)
class MainQuestEnd:
    """The narration ends this quest, the model says."""

    goal_id: StableId
    outcome: MainQuestOutcome
    """``completed`` or ``failed``."""
    quote: str | None
    """Without one the approval drops the end."""


@dataclass(frozen=True, slots=True)
class MainQuestCandidate:
    """The untrusted main-quest part of one turn; empty while nothing ends."""

    end: MainQuestEnd | None = None


__all__ = ["MainQuestCandidate", "MainQuestEnd"]
