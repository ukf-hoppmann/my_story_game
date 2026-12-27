"""One run in memory for the operations of the goals page."""

from __future__ import annotations

from dataclasses import replace

from story_game.application.ports import GameStateTurnInProgressError
from story_game.application.run_initiator import RunInitiator
from story_game.domain import (
    Goal,
    GoalKind,
    GoalStatus,
    RevisionConflictError,
    StorySequence,
)
from tests.application import turn_context_world as w
from tests.application.test_play_story_turn import INITIATOR, RUN_ID, run_with
from tests.ids import sid

STRANGER = RunInitiator(INITIATOR.issuer, "someone-else")


def quest(status=GoalStatus.OPEN, name="g-main", **changes) -> Goal:
    values = {
        "id": sid(name),
        "kind": GoalKind.MAIN,
        "title": "Finde den Geheimgang",
        "description": "Maren sucht den Geheimgang.",
        "status": status,
        "owner_entity_ids": (w.MAREN,),
        "ended_at": None if status is GoalStatus.OPEN else StorySequence(1),
    }
    values.update(changes)
    return Goal(**values)


class GoalStore:
    """``GameRunReader``, ``GameStateReader`` and ``StateChangeWriter``."""

    def __init__(self, *goals, turns: int = 1, quests_enabled: bool = True) -> None:
        state = w.game_state(
            (w.TAVERN,), *(f"Zug {n}." for n in range(1, turns + 1))
        )
        self.state = replace(
            state,
            world=replace(state.world, goals=goals),
            configuration=replace(
                state.configuration, quests_enabled=quests_enabled
            ),
        )
        self.run = run_with()
        self.turn_running = False
        self.commits = 0

    def load_run(self, run_id):
        assert run_id == RUN_ID
        return self.run

    def load_state(self, run_id, *, revision=None):
        return self.state

    def commit_changes(self, request):
        if self.turn_running:
            raise GameStateTurnInProgressError("läuft")
        if request.changes.base_revision != self.state.revision:
            raise RevisionConflictError("veraltet")
        self.state = self.state.apply(request.changes)
        self.commits += 1
        return self.state
