"""Delegating wrappers that let the existing prompt use cases work on the active set.

The use cases keep addressing ``<package>/<version>``. These wrappers translate
that to the stored key of the active set on the way in and back to the plain
version on the way out, so nothing else needs to know that sets exist. Leaving
them out of the composition root removes the feature.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from story_game.application.llm import InvalidPromptPackageError, PromptPackage
from story_game.application.prompt_management import (
    NewPromptVersion,
    PromptEntryKind,
    PromptPackageReference,
    PromptPackageSource,
    PromptStoreError,
    PromptVersion,
    PromptVersionReader,
    PromptVersionWriter,
)

from .models import DEFAULT_PROMPT_SET, split_stored_version, stored_package_version
from .ports import ActivePromptSetReader, PromptSetSource, PromptSetStoreError


def _stored(active: ActivePromptSetReader, version: str) -> str:
    try:
        return stored_package_version(version, active.active_label())
    except PromptSetStoreError as error:
        raise PromptStoreError("Der aktive Prompt-Satz konnte nicht gelesen werden") from error


def _plain(row: PromptVersion) -> PromptVersion:
    return replace(row, package_version=split_stored_version(row.package_version)[0])


class ActiveSetPromptReader(PromptVersionReader):
    def __init__(self, inner: PromptVersionReader, active: ActivePromptSetReader) -> None:
        self._inner = inner
        self._active = active

    def list_active(self, package_id: str, package_version: str) -> tuple[PromptVersion, ...]:
        rows = self._inner.list_active(package_id, _stored(self._active, package_version))
        return tuple(_plain(row) for row in rows)

    def list_archived(self, package_id: str, package_version: str) -> tuple[PromptVersion, ...]:
        rows = self._inner.list_archived(package_id, _stored(self._active, package_version))
        return tuple(_plain(row) for row in rows)

    def list_history(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> tuple[PromptVersion, ...]:
        rows = self._inner.list_history(
            package_id, _stored(self._active, package_version), kind, key
        )
        return tuple(_plain(row) for row in rows)


class ActiveSetPromptWriter(PromptVersionWriter):
    def __init__(self, inner: PromptVersionWriter, active: ActivePromptSetReader) -> None:
        self._inner = inner
        self._active = active

    def append_versions(self, versions: Sequence[NewPromptVersion]) -> tuple[PromptVersion, ...]:
        scoped = [
            replace(version, package_version=_stored(self._active, version.package_version))
            for version in versions
        ]
        return tuple(_plain(row) for row in self._inner.append_versions(scoped))

    def deactivate_entry(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> None:
        self._inner.deactivate_entry(package_id, _stored(self._active, package_version), kind, key)

    def restore_entry(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> None:
        self._inner.restore_entry(package_id, _stored(self._active, package_version), kind, key)

    def purge_entry(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> None:
        self._inner.purge_entry(package_id, _stored(self._active, package_version), kind, key)


class ActiveSetPackageSource(PromptPackageSource):
    """The shipped original of the active set: what a reset restores."""

    def __init__(
        self,
        default: PromptPackageSource,
        sets: PromptSetSource,
        active: ActivePromptSetReader,
    ) -> None:
        self._default = default
        self._sets = sets
        self._active = active

    def references(self) -> tuple[PromptPackageReference, ...]:
        return self._default.references()

    def load(self, package_id: str, version: str) -> PromptPackage:
        try:
            label = self._active.active_label()
        except PromptSetStoreError as error:
            raise InvalidPromptPackageError(
                "Der aktive Prompt-Satz konnte nicht gelesen werden"
            ) from error
        if label == DEFAULT_PROMPT_SET:
            return self._default.load(package_id, version)
        return self._sets.load_set(package_id, version, label)


class PromptSetSeedSource(PromptPackageSource):
    """The shipped sets as packages keyed by their stored version, for seeding."""

    def __init__(self, sets: PromptSetSource) -> None:
        self._sets = sets

    def references(self) -> tuple[PromptPackageReference, ...]:
        return tuple(
            PromptPackageReference(
                reference.package_id,
                stored_package_version(reference.package_version, reference.label),
            )
            for reference in self._sets.references()
        )

    def load(self, package_id: str, version: str) -> PromptPackage:
        plain, label = split_stored_version(version)
        return self._sets.load_set(package_id, plain, label)


__all__ = [
    "ActiveSetPackageSource",
    "ActiveSetPromptReader",
    "ActiveSetPromptWriter",
    "PromptSetSeedSource",
]
