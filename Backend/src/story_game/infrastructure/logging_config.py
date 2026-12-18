"""Composition-root logging setup: two structlog profiles, stdout + file.

TASK-024 asks for two deliberately different profiles, selected by an
explicit mode switch rather than by log level alone, so a misconfigured
level can never accidentally leak raw data in production:

- ``prod`` (default): level ``INFO`` unless overridden, JSON lines.
  Only ``DiagnosticsLog.record()`` events (closed, typed, pre-redacted)
  are ever emitted.
- ``debug``: level ``DEBUG``, a colored console renderer readable in a
  terminal. In addition to ``record()`` events, this is the only profile
  in which ``DiagnosticsLog.trace()`` calls (and the LM Studio client's raw
  prompt/response logging) actually render anything.

Both profiles write to stdout *and* to a rotating file — the destination is
an orthogonal concern from which events get emitted (the mode). The active
settings come from ``configs/app.toml`` (see
``infrastructure/configuration/app_config.py``), which
``STORY_GAME_LOG_MODE``/``STORY_GAME_LOG_LEVEL`` may still override without
touching the checked-in file — see ``LoggingSettings.resolve()``.
"""

from __future__ import annotations

import logging
import logging.handlers
import sys
from pathlib import Path

import structlog

from story_game.utils.logging import log_context
from story_game.utils.logging.settings import LoggingMode, LoggingSettings


def merge_log_context(
    logger: object, method_name: str, event_dict: structlog.typing.EventDict
) -> structlog.typing.EventDict:
    """Übergang (TASK-075): structlog liest den Kontext aus ``log_context``."""

    return {**log_context.current(), **event_dict}


def configure_logging(settings: LoggingSettings) -> None:
    """Configure stdlib logging and structlog once, for the whole process."""

    level_name = settings.level if not (settings.mode is LoggingMode.DEBUG) else "DEBUG"
    level = logging.getLevelNamesMapping().get(level_name.upper(), logging.INFO)

    shared_processors: list[structlog.typing.Processor] = [
        merge_log_context,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
    ]
    renderer: structlog.typing.Processor = (
        structlog.dev.ConsoleRenderer()
        if (settings.mode is LoggingMode.DEBUG)
        else structlog.processors.JSONRenderer()
    )
    formatter = structlog.stdlib.ProcessorFormatter(processor=renderer)

    handlers: list[logging.Handler] = [_stream_handler(formatter)]
    if settings.file_path:
        handlers.append(_file_handler(settings, formatter))

    root_logger = logging.getLogger()
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)
    for handler in handlers:
        root_logger.addHandler(handler)
    root_logger.setLevel(level)
    # httpx logs one INFO line per request ("HTTP Request: …") that drowns the
    # turn lines; llm.call already summarises each call.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    structlog.configure(
        processors=shared_processors,
        wrapper_class=structlog.make_filtering_bound_logger(level),
        logger_factory=structlog.stdlib.LoggerFactory(),
        # Deliberately not cached: this process runs many tests that each
        # reconfigure structlog (e.g. via LogCapture) in the same
        # interpreter. Caching the first resolved logger would make later
        # reconfiguration silently no-op for already-obtained loggers.
        cache_logger_on_first_use=False,
    )


def _stream_handler(formatter: structlog.stdlib.ProcessorFormatter) -> logging.Handler:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    return handler


def _file_handler(
    settings: LoggingSettings, formatter: structlog.stdlib.ProcessorFormatter
) -> logging.Handler:
    assert settings.file_path is not None
    file_path = Path(settings.file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        file_path,
        maxBytes=settings.file_max_bytes,
        backupCount=settings.file_backup_count,
    )
    handler.setFormatter(formatter)
    return handler


__all__ = ["LoggingMode", "LoggingSettings", "configure_logging", "merge_log_context"]
