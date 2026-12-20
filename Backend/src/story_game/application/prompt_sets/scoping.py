"""Delegating wrappers that let the existing prompt use cases work on the active set.

The use cases keep addressing ``<package>/<version>``. These wrappers translate
that to the stored key of the active set on the way in and back to the plain
version on the way out, so nothing else needs to know that sets exist. Leaving
them out of the composition root removes the feature.

A set *overlays* the default: an entry the set has replaces the default's, an
entry it lacks (for example an option the admin added by hand) shows the
default's. Options are shared: a new option, and archiving, restoring or
purging one, always act on the default (and on the active set if it holds its
own copy), so every set sees the same list of options.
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

_KIND_ORDER = {
    PromptEntryKind.TASK: 0,
    PromptEntryKind.OPTION: 1,
    PromptEntryKind.IMAGE_STYLE: 2,
    PromptEntryKind.DIRECTIVE: 3,
}


def _label(active: ActivePromptSetReader) -> str:
    try:
        return active.active_label()
    except PromptSetStoreError as error:
        raise PromptStoreError("Der aktive Prompt-Satz konnte nicht gelesen werden") from error


def _plain(row: PromptVersion) -> PromptVersion:
    return replace(row, package_version=split_stored_version(row.package_version)[0])


def _overlay(
    default: tuple[PromptVersion, ...], own: tuple[PromptVersion, ...]
) -> tuple[PromptVersion, ...]:
    """The default's entries, each replaced by the set's own entry of the same key."""
    merged = {(row.entry.kind, row.entry.key): row for row in default}
    merged.update({(row.entry.kind, row.entry.key): row for row in own})
    return tuple(
        sorted(
            merged.values(),
            key=lambda row: (_KIND_ORDER[row.entry.kind], row.entry.position, row.entry.key),
        )
    )


class ActiveSetPromptReader(PromptVersionReader):
    def __init__(self, inner: PromptVersionReader, active: ActivePromptSetReader) -> None:
        self._inner = inner
        self._active = active

    def list_active(self, package_id: str, package_version: str) -> tuple[PromptVersion, ...]:
        label = _label(self._active)
        default = self._inner.list_active(package_id, package_version)
        if label == DEFAULT_PROMPT_SET:
            return default
        own = self._inner.list_active(package_id, stored_package_version(package_version, label))
        return tuple(_plain(row) for row in _overlay(default, own))

    def list_archived(self, package_id: str, package_version: str) -> tuple[PromptVersion, ...]:
        label = _label(self._active)
        default = self._inner.list_archived(package_id, package_version)
        if label == DEFAULT_PROMPT_SET:
            return default
        stored = stored_package_version(package_version, label)
        active_keys = {
            (row.entry.kind, row.entry.key) for row in self._inner.list_active(package_id, stored)
        }
        own = self._inner.list_archived(package_id, stored)
        kept = tuple(row for row in default if (row.entry.kind, row.entry.key) not in active_keys)
        return tuple(_plain(row) for row in _overlay(kept, own))

    def list_history(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> tuple[PromptVersion, ...]:
        label = _label(self._active)
        if label != DEFAULT_PROMPT_SET:
            own = self._inner.list_history(
                package_id, stored_package_version(package_version, label), kind, key
            )
            if own:
                return tuple(_plain(row) for row in own)
        return self._inner.list_history(package_id, package_version, kind, key)


class ActiveSetPromptWriter(PromptVersionWriter):
    """Writes edits to the active set and option structure to the default.

    ``reader`` is the unscoped store: it tells whether an entry already exists
    in the default (then an edit belongs to the set) or is new (then it belongs
    to the default and shows in every set).
    """

    def __init__(
        self,
        inner: PromptVersionWriter,
        reader: PromptVersionReader,
        active: ActivePromptSetReader,
    ) -> None:
        self._inner = inner
        self._reader = reader
        self._active = active

    def _known_in_default(self, version: NewPromptVersion) -> bool:
        return bool(
            self._reader.list_history(
                version.package_id,
                version.package_version,
                version.entry.kind,
                version.entry.key,
            )
        )

    def append_versions(self, versions: Sequence[NewPromptVersion]) -> tuple[PromptVersion, ...]:
        label = _label(self._active)
        scoped = [
            replace(
                version,
                package_version=stored_package_version(version.package_version, label),
            )
            if label != DEFAULT_PROMPT_SET and self._known_in_default(version)
            else version
            for version in versions
        ]
        return tuple(_plain(row) for row in self._inner.append_versions(scoped))

    def _targets(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> tuple[str, ...]:
        """The default always, plus the active set when it holds its own copy of the entry."""
        label = _label(self._active)
        if label == DEFAULT_PROMPT_SET:
            return (package_version,)
        stored = stored_package_version(package_version, label)
        if self._reader.list_history(package_id, stored, kind, key):
            return (package_version, stored)
        return (package_version,)

    def deactivate_entry(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> None:
        for target in self._targets(package_id, package_version, kind, key):
            self._inner.deactivate_entry(package_id, target, kind, key)

    def restore_entry(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> None:
        for target in self._targets(package_id, package_version, kind, key):
            self._inner.restore_entry(package_id, target, kind, key)

    def purge_entry(
        self, package_id: str, package_version: str, kind: PromptEntryKind, key: str
    ) -> None:
        for target in self._targets(package_id, package_version, kind, key):
            self._inner.purge_entry(package_id, target, kind, key)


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
