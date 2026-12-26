"""Archive one scene image: the first, reversible step of its removal."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.ports import GameRunReader
from story_game.application.run_initiator import RunInitiator
from story_game.domain import StableId

from .errors import SceneImageError, SceneImageErrorKind
from .models import SceneImageRecord, SceneImageStatus
from .ports import SceneImageArchiver, SceneImageReader, SceneImageStoreError
from .run_access import is_run_member


@dataclass(frozen=True, slots=True)
class ArchiveSceneImageRequest:
    run_id: StableId
    image_id: StableId
    initiator: RunInitiator


class ArchiveSceneImage:
    """Move an image to the trash (``active -> archived``), keeping its history.

    Blocking rules live here, not in an adapter or the UI. An image that is
    still being generated is blocked, because its result would be written to a
    record nobody can see any more; one whose generation is older than
    ``active_window`` counts as abandoned and may be archived. A caller outside
    the run gets the same "not found" as for a missing or already archived
    image. Purging and restoring are separate operations.
    """

    def __init__(
        self,
        runs: GameRunReader,
        reader: SceneImageReader,
        archiver: SceneImageArchiver,
        now: Callable[[], datetime],
        active_window: timedelta,
    ) -> None:
        self._runs = runs
        self._reader = reader
        self._archiver = archiver
        self._now = now
        self._active_window = active_window

    def apply(
        self, request: ArchiveSceneImageRequest
    ) -> OperationResult[SceneImageRecord, SceneImageError]:
        try:
            record = (
                self._reader.get(request.run_id, request.image_id)
                if is_run_member(self._runs, request.run_id, request.initiator)
                else None
            )
            if record is None:
                return Failure(
                    SceneImageError(
                        SceneImageErrorKind.NOT_FOUND, "Das Szenenbild wurde nicht gefunden."
                    )
                )
            now = self._now()
            if (
                record.status is SceneImageStatus.PENDING
                and record.created_at > now - self._active_window
            ):
                return Failure(
                    SceneImageError(
                        SceneImageErrorKind.IN_PROGRESS,
                        "Das Szenenbild wird noch erzeugt und kann noch nicht entfernt werden.",
                    )
                )
            self._archiver.archive(record.image_id, now)
        except SceneImageStoreError:
            return Failure(
                SceneImageError(
                    SceneImageErrorKind.STORE_UNAVAILABLE,
                    "Das Szenenbild konnte nicht entfernt werden.",
                )
            )
        return Success(record)


__all__ = ["ArchiveSceneImage", "ArchiveSceneImageRequest"]
