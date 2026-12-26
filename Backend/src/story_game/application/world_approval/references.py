"""The handles and local references of one proposal and what they stand for."""

from __future__ import annotations

from typing import Mapping

from story_game.application.diagnostics import RefShape, ref_shape
from story_game.application.world_approval.approval_data import ItemKey
from story_game.domain import StableId


class UnknownReference(Exception):
    """A handle or local reference the proposal cannot resolve.

    ``str(error)`` is the user-facing text and may contain the model's value;
    the diagnostics only get ``area``, ``shape`` and ``code`` (a domain code).
    """

    def __init__(self, message: str, *, shape: RefShape | None = None) -> None:
        super().__init__(message)
        self.shape = shape


class UnusableReference(Exception):
    """A reference to a new entity that was itself dropped for its local reference."""

    def __init__(self, entity: ItemKey) -> None:
        super().__init__("unusable reference")
        self.entity = entity


class References:
    """Resolve the references of one proposal and remember what an item needs."""

    def __init__(
        self,
        entities: dict[str, StableId],
        poisoned: dict[str, ItemKey],
        new_entities: dict[StableId, ItemKey],
    ) -> None:
        self.entities = entities
        self.poisoned = poisoned
        self.new_entities = new_entities
        self.needs: list[StableId] = []

    def entity(self, reference: str) -> StableId:
        if reference in self.poisoned:
            raise UnusableReference(self.poisoned[reference])
        found = resolve(reference, self.entities)
        if found in self.new_entities:
            self.needs.append(found)
        return found

    def take_needs(self) -> tuple[StableId, ...]:
        needs, self.needs = tuple(dict.fromkeys(self.needs)), []
        return needs


def resolve(reference: str, known: Mapping[str, StableId]) -> StableId:
    try:
        return known[reference]
    except KeyError as error:
        raise UnknownReference(
            f"Unbekannte Referenz: {reference!r}", shape=ref_shape(reference)
        ) from error


__all__ = ["References", "UnknownReference", "UnusableReference", "resolve"]
