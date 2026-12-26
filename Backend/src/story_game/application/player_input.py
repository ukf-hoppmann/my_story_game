"""Stored player inputs: the model behind the ``PlayerInputStore`` port."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from story_game.domain import StableId


class PlayerInputStatus(StrEnum):
    PENDING = "pending"
    DONE = "done"
    FAILED = "failed"
    ARCHIVED = "archived"


@dataclass(frozen=True, slots=True)
class PlayerInputFailure:
    """Why an input failed. ``kind`` is a machine-readable error kind."""

    kind: str
    message: str
    timeout_seconds: float | None = None

    def __post_init__(self) -> None:
        kind, message = self.kind.strip(), self.message.strip()
        if not kind or not message:
            raise ValueError("Ein Eingabefehler benötigt Art und Meldung")
        if self.timeout_seconds is not None and self.timeout_seconds <= 0:
            raise ValueError("Das Zeitlimit muss positiv sein")
        object.__setattr__(self, "kind", kind)
        object.__setattr__(self, "message", message)


@dataclass(frozen=True, slots=True)
class NewPlayerInput:
    """An input to store as ``pending``; the application creates its id."""

    input_id: StableId
    run_id: StableId
    issuer: str
    subject: str
    text: str | None
    """``None`` lets the story continue without an input; empty is invalid."""

    def __post_init__(self) -> None:
        if self.text is None:
            return
        text = self.text.strip()
        if not text:
            raise ValueError("Die Spielereingabe darf nicht leer sein")
        object.__setattr__(self, "text", text)


@dataclass(frozen=True, slots=True)
class PlayerInput:
    input_id: StableId
    run_id: StableId
    issuer: str
    subject: str
    text: str | None
    status: PlayerInputStatus
    created_at: datetime
    updated_at: datetime
    failure: PlayerInputFailure | None = None
    turn_id: StableId | None = None
    archived_at: datetime | None = None
