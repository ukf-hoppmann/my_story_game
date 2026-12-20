"""List the prompt sets and switch the active one."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Failure, OperationResult, Success
from story_game.application.prompt_management import (
    PromptEntryKind,
    PromptStoreError,
    PromptVersionReader,
)

from .errors import PromptSetError, PromptSetErrorKind
from .models import (
    DEFAULT_PROMPT_SET,
    PromptSetInfo,
    PromptSetOverview,
    stored_package_version,
)
from .ports import (
    ActivePromptSetReader,
    ActivePromptSetWriter,
    PromptSetSource,
    PromptSetStoreError,
)


def _failure(kind: PromptSetErrorKind, message: str) -> Failure[PromptSetError]:
    return Failure(PromptSetError(kind, message))


def _store_unavailable() -> Failure[PromptSetError]:
    return _failure(
        PromptSetErrorKind.STORE_UNAVAILABLE,
        "Die Prompt-Sätze konnten nicht gelesen oder gespeichert werden.",
    )


def _option_keys(reader: PromptVersionReader, package_id: str, stored_version: str) -> set[str] | None:
    rows = reader.list_active(package_id, stored_version)
    if not rows:
        return None
    return {row.entry.key for row in rows if row.entry.kind is PromptEntryKind.OPTION}


def _sets(
    source: PromptSetSource,
    reader: PromptVersionReader,
    package_id: str,
    package_version: str,
    active: str,
) -> tuple[PromptSetInfo, ...] | None:
    """The default plus every shipped set that was seeded; ``None`` without a default."""
    default_options = _option_keys(reader, package_id, package_version)
    if default_options is None:
        return None
    infos = [PromptSetInfo(DEFAULT_PROMPT_SET, active == DEFAULT_PROMPT_SET, ())]
    labels = sorted(
        reference.label
        for reference in source.references()
        if (reference.package_id, reference.package_version) == (package_id, package_version)
    )
    for label in labels:
        options = _option_keys(reader, package_id, stored_package_version(package_version, label))
        if options is None:
            continue
        infos.append(
            PromptSetInfo(label, active == label, tuple(sorted(default_options - options)))
        )
    return tuple(infos)


@dataclass(frozen=True, slots=True)
class ListPromptSetsRequest:
    package_id: str
    package_version: str


class ListPromptSets:
    def __init__(
        self,
        source: PromptSetSource,
        reader: PromptVersionReader,
        active: ActivePromptSetReader,
    ) -> None:
        self._source = source
        self._reader = reader
        self._active = active

    def apply(
        self, request: ListPromptSetsRequest
    ) -> OperationResult[PromptSetOverview, PromptSetError]:
        try:
            active = self._active.active_label()
            sets = _sets(
                self._source, self._reader, request.package_id, request.package_version, active
            )
        except (PromptSetStoreError, PromptStoreError):
            return _store_unavailable()
        if sets is None:
            return _failure(PromptSetErrorKind.NOT_FOUND, "Das Promptpaket wurde nicht gefunden.")
        return Success(PromptSetOverview(active, sets))


@dataclass(frozen=True, slots=True)
class SelectPromptSetRequest:
    package_id: str
    package_version: str
    label: str
    editor: str


class SelectPromptSet:
    """Make one set the active one, unless it lacks options a game may have chosen."""

    def __init__(
        self,
        source: PromptSetSource,
        reader: PromptVersionReader,
        active: ActivePromptSetWriter,
    ) -> None:
        self._source = source
        self._reader = reader
        self._active = active

    def apply(
        self, request: SelectPromptSetRequest
    ) -> OperationResult[PromptSetOverview, PromptSetError]:
        try:
            sets = _sets(
                self._source, self._reader, request.package_id, request.package_version, request.label
            )
            if sets is None:
                return _failure(
                    PromptSetErrorKind.NOT_FOUND, "Das Promptpaket wurde nicht gefunden."
                )
            chosen = next((info for info in sets if info.label == request.label), None)
            if chosen is None:
                return _failure(
                    PromptSetErrorKind.NOT_FOUND,
                    f"Der Prompt-Satz {request.label!r} ist nicht vorhanden.",
                )
            if chosen.missing_options:
                return _failure(
                    PromptSetErrorKind.INCOMPATIBLE,
                    f"Dem Prompt-Satz {request.label!r} fehlen Optionen: "
                    + ", ".join(chosen.missing_options),
                )
            self._active.set_active_label(request.label, request.editor)
        except (PromptSetStoreError, PromptStoreError):
            return _store_unavailable()
        return Success(PromptSetOverview(request.label, sets))


@dataclass(frozen=True, slots=True)
class PromptSetOperations:
    """The prompt-set operations the HTTP adapter needs, grouped as one value."""

    list: ListPromptSets
    select: SelectPromptSet


__all__ = [
    "ListPromptSets",
    "PromptSetOperations",
    "ListPromptSetsRequest",
    "SelectPromptSet",
    "SelectPromptSetRequest",
]
