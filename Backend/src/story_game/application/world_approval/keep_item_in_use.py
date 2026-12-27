"""Decide whether what the proposal stored about an item keeps it (no model)."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.contracts import Success
from story_game.domain import AddLink, StableId, StateOperation, UpdateEntity


@dataclass(frozen=True, slots=True)
class KeepItemInUseRequest:
    item_id: StableId
    """An item the proposal deactivates."""
    stored: tuple[StateOperation, ...]
    """The operations of the proposal's items that are applied."""


class KeepItemInUse:
    """Whether the deactivation must not hold: an applied update or added link
    names the item. What was dropped as superseded, duplicate or invalid is not
    among them."""

    def apply(self, request: KeepItemInUseRequest) -> Success[bool]:
        return Success(
            any(
                (
                    isinstance(operation, AddLink)
                    and request.item_id
                    in (operation.link.source_id, operation.link.target_id)
                )
                or (
                    isinstance(operation, UpdateEntity)
                    and operation.entity.id == request.item_id
                )
                for operation in request.stored
            )
        )


__all__ = ["KeepItemInUse", "KeepItemInUseRequest"]
