"""Narrow ports owned by the scene-image automation setting."""

from __future__ import annotations

from typing import Protocol

from .models import SceneImageAutomationSetting


class SceneImageAutomationStoreError(Exception):
    """The stored automation setting cannot be read or written."""


class SceneImageAutomationSettingReader(Protocol):
    def load(self) -> SceneImageAutomationSetting | None:
        """The stored setting, or ``None`` when none was ever saved."""
        ...


class SceneImageAutomationSettingWriter(Protocol):
    def save(self, setting: SceneImageAutomationSetting) -> SceneImageAutomationSetting: ...


__all__ = [
    "SceneImageAutomationSettingReader",
    "SceneImageAutomationSettingWriter",
    "SceneImageAutomationStoreError",
]
