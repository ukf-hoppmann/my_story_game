"""Read-side operations; each checks that the caller is a member of the run."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.ports import GameRunReader
from story_game.application.run_initiator import RunInitiator
from story_game.domain import StableId

from .errors import SceneImageError, SceneImageErrorKind
from .models import (
    SceneImageCapabilities,
    SceneImageContent,
    SceneImageDefaults,
    SceneImageRecord,
)
from .ports import SceneImageReader, SceneImageStoreError
from .run_access import is_run_member

_LIST_LIMIT = 50


def _not_found() -> Failure[SceneImageError]:
    # Identical for a missing image and for a caller outside the run, so an
    # image's existence is not observable by anyone but the run's members.
    return Failure(
        SceneImageError(SceneImageErrorKind.NOT_FOUND, "Das Szenenbild wurde nicht gefunden.")
    )


def _unavailable() -> Failure[SceneImageError]:
    return Failure(
        SceneImageError(
            SceneImageErrorKind.STORE_UNAVAILABLE,
            "Die Szenenbilder konnten nicht gelesen werden.",
        )
    )


@dataclass(frozen=True, slots=True)
class ListSceneImagesRequest:
    run_id: StableId
    initiator: RunInitiator


@dataclass(frozen=True, slots=True)
class LoadSceneImageRequest:
    run_id: StableId
    image_id: StableId
    initiator: RunInitiator


@dataclass(frozen=True, slots=True)
class LoadSceneImageContentRequest:
    run_id: StableId
    image_id: StableId
    initiator: RunInitiator


@dataclass(frozen=True, slots=True)
class ReadSceneImageCapabilitiesRequest:
    pass


class ListSceneImages:
    def __init__(self, runs: GameRunReader, reader: SceneImageReader) -> None:
        self._runs = runs
        self._reader = reader

    def apply(
        self, request: ListSceneImagesRequest
    ) -> OperationResult[tuple[SceneImageRecord, ...], SceneImageError]:
        try:
            if not is_run_member(self._runs, request.run_id, request.initiator):
                return Success(())
            return Success(self._reader.list_for_run(request.run_id, _LIST_LIMIT))
        except SceneImageStoreError:
            return _unavailable()


class LoadSceneImage:
    def __init__(self, runs: GameRunReader, reader: SceneImageReader) -> None:
        self._runs = runs
        self._reader = reader

    def apply(
        self, request: LoadSceneImageRequest
    ) -> OperationResult[SceneImageRecord, SceneImageError]:
        try:
            if not is_run_member(self._runs, request.run_id, request.initiator):
                return _not_found()
            record = self._reader.get(request.run_id, request.image_id)
        except SceneImageStoreError:
            return _unavailable()
        return _not_found() if record is None else Success(record)


class LoadSceneImageContent:
    def __init__(self, runs: GameRunReader, reader: SceneImageReader) -> None:
        self._runs = runs
        self._reader = reader

    def apply(
        self, request: LoadSceneImageContentRequest
    ) -> OperationResult[SceneImageContent, SceneImageError]:
        try:
            if not is_run_member(self._runs, request.run_id, request.initiator):
                return _not_found()
            content = self._reader.load_content(request.run_id, request.image_id)
        except SceneImageStoreError:
            return _unavailable()
        return _not_found() if content is None else Success(content)


class ReadSceneImageCapabilities:
    """Report that the feature is enabled and how many turns feed one image.

    Which model, LoRAs and refinement are used is the admin's setting; the
    player's UI does not need it, and no provider is asked.
    """

    def __init__(self, defaults: SceneImageDefaults) -> None:
        self._defaults = defaults

    def apply(
        self, request: ReadSceneImageCapabilitiesRequest
    ) -> OperationResult[SceneImageCapabilities, SceneImageError]:
        return Success(
            SceneImageCapabilities(enabled=True, turn_window=self._defaults.turn_window)
        )



__all__ = [
    "ListSceneImages",
    "ListSceneImagesRequest",
    "LoadSceneImage",
    "LoadSceneImageContent",
    "LoadSceneImageContentRequest",
    "LoadSceneImageRequest",
    "ReadSceneImageCapabilities",
    "ReadSceneImageCapabilitiesRequest",
]
