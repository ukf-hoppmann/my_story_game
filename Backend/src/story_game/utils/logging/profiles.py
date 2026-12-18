"""Profil-Builder (Composition Builder) des Logging-Baukastens.

Der Logmodus wählt das Profil, nicht das Level:

- ``prod``: Betrieb → stdout (JSON) und Betriebsdatei. Analyse und Inhalt
  haben keinen Schreiber, ihre Einträge werden verworfen.
- ``debug``: Betrieb → stdout (Konsole) und Betriebsdatei; Analyse → eigene
  JSON-Zeilen-Datei; Inhalt → eigene JSON-Zeilen-Datei.

Das Level filtert nur innerhalb eines Kanals. Im Modus ``debug`` gilt immer
``DEBUG``, damit die Analyse nicht von einer zu hoch eingestellten Stufe
abgeschnitten wird.
"""

from __future__ import annotations

import logging
from story_game.utils.logging.router import LogChannel, LogLevel, LogRouter
from story_game.utils.logging.settings import LoggingMode, LoggingSettings
from story_game.utils.logging.sinks import (
    JsonlFileSink,
    LogSink,
    StdoutFormat,
    StdoutSink,
)

_FOREIGN_LOGGERS_AT_WARNING = ("httpx", "httpcore")
_UVICORN_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")


def build_log_router(
    settings: LoggingSettings, *, install_bridge: bool = True
) -> LogRouter:
    debug = settings.mode is LoggingMode.DEBUG
    operational: list[LogSink] = [
        StdoutSink(StdoutFormat.CONSOLE if debug else StdoutFormat.JSON)
    ]
    if settings.file_path:
        operational.append(
            JsonlFileSink(
                settings.file_path, settings.file_max_bytes, settings.file_backup_count
            )
        )
    sinks: dict[LogChannel, list[LogSink]] = {LogChannel.OPERATIONAL: operational}
    if debug:
        if settings.analysis_file_path:
            sinks[LogChannel.ANALYSIS] = [
                JsonlFileSink(
                    settings.analysis_file_path,
                    settings.analysis_file_max_bytes,
                    settings.analysis_file_backup_count,
                )
            ]
        if settings.content_file_path:
            sinks[LogChannel.CONTENT] = [
                JsonlFileSink(
                    settings.content_file_path,
                    settings.content_file_max_bytes,
                    settings.content_file_backup_count,
                )
            ]
    level = LogLevel.DEBUG if debug else LogLevel.parse(settings.level)
    router = LogRouter(sinks, level)
    if install_bridge:
        install_stdlib_bridge(router, level)
    return router


class RouterHandler(logging.Handler):
    """Leitet Fremd-Logs der Standardbibliothek in den Betriebskanal."""

    def __init__(self, router: LogRouter) -> None:
        super().__init__()
        self._router = router
        self._formatter = logging.Formatter()

    def emit(self, record: logging.LogRecord) -> None:
        fields: dict[str, object] = {"logger": record.name}
        if record.exc_info:
            fields["exception"] = self._formatter.formatException(record.exc_info)
        self._router.emit(
            LogChannel.OPERATIONAL, record.getMessage(), _level_of(record.levelno), **fields
        )


def _level_of(levelno: int) -> LogLevel:
    if levelno >= logging.ERROR:
        return LogLevel.ERROR
    if levelno >= logging.WARNING:
        return LogLevel.WARNING
    if levelno >= logging.INFO:
        return LogLevel.INFO
    return LogLevel.DEBUG


def install_stdlib_bridge(router: LogRouter, level: LogLevel) -> None:
    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
    root.addHandler(RouterHandler(router))
    root.setLevel(int(level))
    for name in _UVICORN_LOGGERS:
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    # httpx loggt je Anfrage eine INFO-Zeile, die die Zugzeilen überdeckt;
    # ``llm.call`` fasst jeden Aufruf bereits zusammen.
    for name in _FOREIGN_LOGGERS_AT_WARNING:
        logging.getLogger(name).setLevel(logging.WARNING)


__all__ = ["RouterHandler", "build_log_router", "install_stdlib_bridge"]
