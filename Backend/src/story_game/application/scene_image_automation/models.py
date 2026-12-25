"""The global setting for automatic scene images."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

MIN_EVERY_TURNS = 1
MAX_EVERY_TURNS = 50


@dataclass(frozen=True, slots=True)
class SceneImageAutomationSetting:
    """Whether images are created automatically, and after how many turns.

    ``every_turns`` counts from the turn of the run's latest image. Without a
    stored value the automation is off, because every image costs money;
    ``updated_at`` and ``updated_by`` are then ``None``.
    """

    enabled: bool
    every_turns: int
    updated_at: datetime | None = None
    updated_by: str | None = None


DEFAULT_SCENE_IMAGE_AUTOMATION = SceneImageAutomationSetting(enabled=False, every_turns=5)


__all__ = [
    "DEFAULT_SCENE_IMAGE_AUTOMATION",
    "MAX_EVERY_TURNS",
    "MIN_EVERY_TURNS",
    "SceneImageAutomationSetting",
]
