"""Narrow ports owned by the turn-schedule setting."""

from __future__ import annotations

from typing import Protocol

from .models import TurnScheduleSetting


class TurnScheduleStoreError(Exception):
    """The stored turn schedule cannot be read or written."""


class TurnScheduleSettingReader(Protocol):
    def load(self) -> TurnScheduleSetting | None:
        """The stored setting, or ``None`` when none was ever saved."""
        ...


class TurnScheduleSettingWriter(Protocol):
    def save(self, setting: TurnScheduleSetting) -> TurnScheduleSetting: ...


class TurnSchedulePolicy(Protocol):
    """Decides which model calls of a turn may overlap (root architecture rule 4)."""

    def schedule(self) -> TurnScheduleSetting: ...


__all__ = [
    "TurnSchedulePolicy",
    "TurnScheduleSettingReader",
    "TurnScheduleSettingWriter",
    "TurnScheduleStoreError",
]
