"""Schreiber (Leaf) des Logging-Baukastens.

Ein Schreiber nimmt einen fertigen Eintrag (ein ``dict`` mit JSON-fähigen
Werten) entgegen und schreibt ihn irgendwohin. Er weiß nichts von Kanälen,
Profilen oder Levels. Für jede Datei wird dieselbe Klasse ``JsonlFileSink``
mit anderen Parametern erzeugt.
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import sys
from collections.abc import Mapping
from enum import StrEnum
from pathlib import Path
from threading import Lock
from typing import IO, Protocol


class LogSink(Protocol):
    """Nimmt einen fertigen Logeintrag entgegen."""

    def write(self, entry: Mapping[str, object]) -> None: ...


def to_json_line(entry: Mapping[str, object]) -> str:
    """Eine JSON-Zeile ohne Zeilenumbruch; Unbekanntes wird als Text geschrieben."""

    return json.dumps(entry, ensure_ascii=False, default=str)


class JsonlFileSink:
    """Schreibt je Eintrag eine JSON-Zeile in eine rotierende Datei."""

    def __init__(self, path: str | Path, max_bytes: int, backups: int) -> None:
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        self._handler = logging.handlers.RotatingFileHandler(
            file_path, maxBytes=max_bytes, backupCount=backups, encoding="utf-8"
        )

    def write(self, entry: Mapping[str, object]) -> None:
        record = logging.LogRecord(
            "story_game.sink", logging.INFO, "", 0, to_json_line(entry), None, None
        )
        self._handler.handle(record)

    def close(self) -> None:
        self._handler.close()


class StdoutFormat(StrEnum):
    JSON = "json"
    CONSOLE = "console"


class StdoutSink:
    """Schreibt auf die Standardausgabe, als JSON-Zeile oder lesbare Konsolenzeile."""

    def __init__(
        self, format: StdoutFormat = StdoutFormat.JSON, stream: IO[str] | None = None
    ) -> None:
        self._format = format
        self._stream = stream
        self._lock = Lock()

    def write(self, entry: Mapping[str, object]) -> None:
        line = (
            to_json_line(entry)
            if self._format is StdoutFormat.JSON
            else _console_line(entry)
        )
        stream = self._stream if self._stream is not None else sys.stdout
        with self._lock:
            stream.write(line + "\n")
            stream.flush()


def _console_line(entry: Mapping[str, object]) -> str:
    head = " ".join(
        str(entry[key]) for key in ("timestamp", "level", "event") if key in entry
    )
    rest = " ".join(
        f"{key}={value}"
        for key, value in entry.items()
        if key not in ("timestamp", "level", "event")
    )
    return f"{head} {rest}".rstrip()


class MemorySink:
    """Sammelt Einträge im Speicher (für Tests)."""

    def __init__(self) -> None:
        self.entries: list[dict[str, object]] = []

    def write(self, entry: Mapping[str, object]) -> None:
        self.entries.append(dict(entry))


__all__ = [
    "JsonlFileSink",
    "LogSink",
    "MemorySink",
    "StdoutFormat",
    "StdoutSink",
    "to_json_line",
]
