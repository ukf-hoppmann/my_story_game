"""Expected failures of the prompt sets."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class PromptSetErrorKind(StrEnum):
    NOT_FOUND = "not_found"
    INCOMPATIBLE = "incompatible"
    STORE_UNAVAILABLE = "store_unavailable"


@dataclass(frozen=True, slots=True)
class PromptSetError:
    kind: PromptSetErrorKind
    message: str

    def __post_init__(self) -> None:
        message = self.message.strip()
        if not message:
            raise ValueError("Fehlermeldungen dürfen nicht leer sein")
        object.__setattr__(self, "message", message)


__all__ = ["PromptSetError", "PromptSetErrorKind"]
