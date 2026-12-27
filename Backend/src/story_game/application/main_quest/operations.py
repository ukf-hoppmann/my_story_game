"""The actions of the goals page, as the composition root hands them on."""

from __future__ import annotations

from dataclasses import dataclass

from .abandon_goal import AbandonGoal
from .reopen_goal import ReopenGoal


@dataclass(frozen=True, slots=True)
class GoalOperations:
    abandon: AbandonGoal
    reopen: ReopenGoal


__all__ = ["GoalOperations"]
