"""Read and change the global setting for automatic scene images."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from story_game.application.contracts import Failure, OperationResult, Success

from .errors import SceneImageAutomationError, SceneImageAutomationErrorKind
from .models import (
    DEFAULT_SCENE_IMAGE_AUTOMATION,
    MAX_EVERY_TURNS,
    MIN_EVERY_TURNS,
    SceneImageAutomationSetting,
)
from .ports import (
    SceneImageAutomationSettingReader,
    SceneImageAutomationSettingWriter,
    SceneImageAutomationStoreError,
)


def _store_unavailable() -> Failure[SceneImageAutomationError]:
    return Failure(
        SceneImageAutomationError(
            SceneImageAutomationErrorKind.STORE_UNAVAILABLE,
            "Die Einstellung für automatische Szenenbilder konnte nicht gelesen oder"
            " gespeichert werden.",
        )
    )


@dataclass(frozen=True, slots=True)
class GetSceneImageAutomationRequest:
    pass


class GetSceneImageAutomation:
    """The setting in force; switched off when none was ever stored."""

    def __init__(self, reader: SceneImageAutomationSettingReader) -> None:
        self._reader = reader

    def apply(
        self, request: GetSceneImageAutomationRequest
    ) -> OperationResult[SceneImageAutomationSetting, SceneImageAutomationError]:
        try:
            stored = self._reader.load()
        except SceneImageAutomationStoreError:
            return _store_unavailable()
        return Success(stored or DEFAULT_SCENE_IMAGE_AUTOMATION)


@dataclass(frozen=True, slots=True)
class SetSceneImageAutomationRequest:
    enabled: bool
    every_turns: int
    edited_by: str


class SetSceneImageAutomation:
    """Check the turn count, then store the setting for all games."""

    def __init__(
        self,
        writer: SceneImageAutomationSettingWriter,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._writer = writer
        self._now = now

    def apply(
        self, request: SetSceneImageAutomationRequest
    ) -> OperationResult[SceneImageAutomationSetting, SceneImageAutomationError]:
        if not MIN_EVERY_TURNS <= request.every_turns <= MAX_EVERY_TURNS:
            return Failure(
                SceneImageAutomationError(
                    SceneImageAutomationErrorKind.INVALID_EVERY_TURNS,
                    f"Die Anzahl der Züge muss zwischen {MIN_EVERY_TURNS} und"
                    f" {MAX_EVERY_TURNS} liegen.",
                )
            )
        setting = SceneImageAutomationSetting(
            request.enabled, request.every_turns, self._now(), request.edited_by
        )
        try:
            return Success(self._writer.save(setting))
        except SceneImageAutomationStoreError:
            return _store_unavailable()


@dataclass(frozen=True, slots=True)
class SceneImageAutomationOperations:
    get: GetSceneImageAutomation
    set: SetSceneImageAutomation


__all__ = [
    "GetSceneImageAutomation",
    "GetSceneImageAutomationRequest",
    "SceneImageAutomationOperations",
    "SetSceneImageAutomation",
    "SetSceneImageAutomationRequest",
]
