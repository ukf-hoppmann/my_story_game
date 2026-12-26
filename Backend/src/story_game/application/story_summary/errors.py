"""Expected failures of the story-summary setting."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class StorySummaryErrorKind(StrEnum):
    INVALID_INTERVAL = "invalid_interval"
    STORE_UNAVAILABLE = "store_unavailable"


@dataclass(frozen=True, slots=True)
class StorySummaryError:
    kind: StorySummaryErrorKind
    message: str


__all__ = ["StorySummaryError", "StorySummaryErrorKind"]
