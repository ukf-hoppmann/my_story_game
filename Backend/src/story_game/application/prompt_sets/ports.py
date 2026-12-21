"""Narrow ports owned by the prompt sets."""

from __future__ import annotations

from typing import Protocol

from story_game.application.llm import PromptPackage

from .models import PromptSetReference


class PromptSetStoreError(Exception):
    """Failure of the store that holds the active set."""


class ActivePromptSetReader(Protocol):
    def active_label(self) -> str:
        """The label of the active set; the default when none was ever chosen."""
        ...


class ActivePromptSetWriter(Protocol):
    def set_active_label(self, label: str, editor: str) -> None:
        """Make a set the active one for every game."""
        ...


class PromptSetSource(Protocol):
    """The shipped sets (the TOML files of the sets folders)."""

    def references(self) -> tuple[PromptSetReference, ...]: ...

    def load_set(self, package_id: str, package_version: str, label: str) -> PromptPackage: ...


__all__ = [
    "ActivePromptSetReader",
    "ActivePromptSetWriter",
    "PromptSetSource",
    "PromptSetStoreError",
]
