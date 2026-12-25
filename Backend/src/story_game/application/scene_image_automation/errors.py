"""Expected failures of the scene-image automation setting."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class SceneImageAutomationErrorKind(StrEnum):
    INVALID_EVERY_TURNS = "invalid_every_turns"
    STORE_UNAVAILABLE = "store_unavailable"


@dataclass(frozen=True, slots=True)
class SceneImageAutomationError:
    kind: SceneImageAutomationErrorKind
    message: str


__all__ = ["SceneImageAutomationError", "SceneImageAutomationErrorKind"]
