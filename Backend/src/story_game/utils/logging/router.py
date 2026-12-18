"""Verteiler (Composite) des Logging-Baukastens.

Ein ``LogRouter`` ordnet jedem Kanal eine Liste von Schreibern zu. Er
ergänzt jeden Eintrag um ``event``, ``level``, ``timestamp`` und die IDs des
Log-Kontexts (``log_context``) und reicht ihn an die Schreiber des Kanals.
Ein Kanal ohne Schreiber verwirft seine Einträge: Was geschrieben wird,
entscheidet allein der zusammengesteckte Graph, nie eine Abfrage im Code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from enum import IntEnum, StrEnum

from story_game.utils.logging import log_context
from story_game.utils.logging.sinks import LogSink


class LogChannel(StrEnum):
    OPERATIONAL = "operational"  # Betrieb: was ein Betreiber lesen darf
    ANALYSIS = "analysis"  # Analyse: IDs, Zähler, Codes, Hashes – kein Text
    CONTENT = "content"  # Inhalt: Prompts, Antworten, Prosa, Namen


class LogLevel(IntEnum):
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40

    @classmethod
    def parse(cls, value: str | LogLevel) -> LogLevel:
        if isinstance(value, LogLevel):
            return value
        try:
            return cls[value.strip().upper()]
        except KeyError:
            return cls.INFO

    @property
    def label(self) -> str:
        return self.name.lower()


def _utc_now() -> datetime:
    return datetime.now(UTC)


class LogRouter:
    def __init__(
        self,
        sinks: Mapping[LogChannel, Sequence[LogSink]],
        min_level: str | LogLevel = LogLevel.INFO,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._sinks = {channel: tuple(sinks.get(channel, ())) for channel in LogChannel}
        self._min_level = LogLevel.parse(min_level)
        self._clock = clock

    @classmethod
    def silent(cls) -> LogRouter:
        """Ein Router ohne Schreiber: verwirft alles (Standard für Tests)."""

        return cls({})

    def has_sinks(self, channel: LogChannel) -> bool:
        return bool(self._sinks[channel])

    def emit(
        self,
        channel: LogChannel,
        event: str,
        level: LogLevel,
        **fields: object,
    ) -> None:
        sinks = self._sinks[channel]
        if not sinks or level < self._min_level:
            return
        entry: dict[str, object] = {
            "event": event,
            "level": level.label,
            "timestamp": self._clock().isoformat(),
        }
        entry.update(log_context.current())
        for key, value in fields.items():
            # None überschreibt keine ID aus dem Kontext.
            if value is None and key in entry:
                continue
            entry[key] = value
        for sink in sinks:
            sink.write(entry)


__all__ = ["LogChannel", "LogLevel", "LogRouter"]
