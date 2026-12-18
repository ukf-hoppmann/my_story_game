"""Test helper: a ``LogRouter`` with one in-memory sink per channel."""

from __future__ import annotations

from story_game.utils.logging.router import LogChannel, LogRouter
from story_game.utils.logging.sinks import MemorySink


class CapturedLogs:
    def __init__(self) -> None:
        self.operational = MemorySink()
        self.analysis = MemorySink()
        self.content = MemorySink()
        self.router = LogRouter(
            {
                LogChannel.OPERATIONAL: [self.operational],
                LogChannel.ANALYSIS: [self.analysis],
                LogChannel.CONTENT: [self.content],
            },
            "debug",
        )

    @property
    def entries(self) -> list[dict[str, object]]:
        """The operational entries (what the old structlog capture saw)."""

        return self.operational.entries
