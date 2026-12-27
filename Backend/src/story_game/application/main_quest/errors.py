"""Why an action on goals and main quests is refused."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class GoalErrorKind(StrEnum):
    GOAL_NOT_FOUND = "goal_not_found"
    QUESTS_DISABLED = "quests_disabled"
    GOAL_NOT_OPEN = "goal_not_open"
    GOAL_NOT_ENDED = "goal_not_ended"
    MAIN_QUEST_ALREADY_OPEN = "main_quest_already_open"
    WORLD_TRACKING_DISABLED = "world_tracking_disabled"
    NOTHING_TO_CHECK = "goal_nothing_to_check"
    GOAL_STAGES_INVALID = "goal_stages_invalid"
    GOAL_STAGES_COMPLETE = "goal_stages_complete"
    GOAL_ENTRY_NOT_FOUND = "goal_entry_not_found"


_MESSAGES = {
    GoalErrorKind.GOAL_NOT_FOUND: "Dieses Ziel gibt es in diesem Spiel nicht.",
    GoalErrorKind.QUESTS_DISABLED: "Quests sind für dieses Spiel ausgeschaltet.",
    GoalErrorKind.GOAL_NOT_OPEN: "Das Ziel ist nicht offen.",
    GoalErrorKind.GOAL_NOT_ENDED: "Das Ziel ist noch offen.",
    GoalErrorKind.MAIN_QUEST_ALREADY_OPEN: "Es ist schon eine andere Hauptquest offen.",
    GoalErrorKind.WORLD_TRACKING_DISABLED: (
        "Ohne Weltverfolgung lässt sich keine Quest prüfen oder vorschlagen."
    ),
    GoalErrorKind.NOTHING_TO_CHECK: (
        "Seit dem Beginn der Quest gibt es noch keinen Zug."
    ),
    GoalErrorKind.GOAL_STAGES_INVALID: (
        "So sind die Etappen nicht möglich: eine bis drei, jede mit Text und "
        "einer Anzahl von 1 bis 5, die nicht kleiner ist als schon gezählt."
    ),
    GoalErrorKind.GOAL_STAGES_COMPLETE: (
        "Damit wäre die Quest erledigt. Selbst als erledigt markieren lässt "
        "sie sich nicht."
    ),
    GoalErrorKind.GOAL_ENTRY_NOT_FOUND: "Diesen gezählten Eintrag gibt es nicht.",
}


@dataclass(frozen=True, slots=True)
class GoalError:
    kind: GoalErrorKind

    @property
    def message(self) -> str:
        return _MESSAGES[self.kind]


__all__ = ["GoalError", "GoalErrorKind"]
