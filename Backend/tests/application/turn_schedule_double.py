"""In-memory stand-ins for the turn schedule, shared by several tests."""

from __future__ import annotations

from story_game.application.turn_schedule import TurnScheduleSetting, TurnScheduleStoreError


class InMemoryTurnScheduleStore:
    """Reader and writer in one: holds at most one stored setting."""

    def __init__(self, stored: TurnScheduleSetting | None = None) -> None:
        self.stored = stored
        self.fail_with: TurnScheduleStoreError | None = None

    def load(self) -> TurnScheduleSetting | None:
        self._maybe_fail()
        return self.stored

    def save(self, setting: TurnScheduleSetting) -> TurnScheduleSetting:
        self._maybe_fail()
        self.stored = setting
        return setting

    def _maybe_fail(self) -> None:
        if self.fail_with is not None:
            raise self.fail_with


class FixedTurnSchedulePolicy:
    """A policy double that always answers the same."""

    def __init__(self, max_parallel_calls: int = 3, summary_alongside: bool = True) -> None:
        self.setting = TurnScheduleSetting(max_parallel_calls, summary_alongside)

    def schedule(self) -> TurnScheduleSetting:
        return self.setting
