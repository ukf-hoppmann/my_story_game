"""The user's actions on goals and main quests, as the composition root hands them on."""

from __future__ import annotations

from dataclasses import dataclass

from .abandon_goal import AbandonGoal
from .change_goal_stages import ChangeGoalStages
from .propose_main_quest import ProposeMainQuest
from .recheck_main_quest import RecheckMainQuest
from .remove_goal_entry import RemoveGoalEntry
from .reopen_goal import ReopenGoal
from .start_main_quest import StartMainQuest


@dataclass(frozen=True, slots=True)
class GoalOperations:
    abandon: AbandonGoal
    reopen: ReopenGoal
    recheck: RecheckMainQuest
    propose: ProposeMainQuest
    start: StartMainQuest
    change_stages: ChangeGoalStages
    remove_entry: RemoveGoalEntry


__all__ = ["GoalOperations"]
