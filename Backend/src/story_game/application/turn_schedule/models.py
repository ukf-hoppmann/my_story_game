"""The global schedule of a turn's model calls after the narration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

MIN_PARALLEL_CALLS = 1
MAX_PARALLEL_CALLS = 4
"""Three extraction parts and the summary at once. A turn can have two more
calls, the main quest and, with a summary, the tidying; they wait for a free
slot."""


@dataclass(frozen=True, slots=True)
class TurnScheduleSetting:
    """How many calls run at the same time, and whether the summary is one of them.

    ``updated_at`` and ``updated_by`` are ``None`` until an admin changes it.
    """

    max_parallel_calls: int
    summary_alongside_extraction: bool
    updated_at: datetime | None = None
    updated_by: str | None = None

    @property
    def summary_runs_alongside(self) -> bool:
        """With one call at a time there is nothing to run alongside."""
        return self.summary_alongside_extraction and self.max_parallel_calls > 1


DEFAULT_TURN_SCHEDULE = TurnScheduleSetting(
    max_parallel_calls=MAX_PARALLEL_CALLS, summary_alongside_extraction=True
)
"""As many calls at once as allowed; a weaker machine lowers it in the settings."""


__all__ = [
    "DEFAULT_TURN_SCHEDULE",
    "MAX_PARALLEL_CALLS",
    "MIN_PARALLEL_CALLS",
    "TurnScheduleSetting",
]
