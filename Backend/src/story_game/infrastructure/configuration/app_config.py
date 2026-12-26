"""Validated TOML configuration for the central, versioned application settings.

Mirrors ``llm.py``'s ``TomlLlmConfigurationLoader`` style (unknown-key
rejection, explicit type/range validation, wraps parse errors into one
project-specific error type). Currently three sections: ``[logging]``,
``[story_summary]`` and ``[scene_image]``. A missing file, or a missing section within it, is not
an error — callers get the hardcoded settings defaults, so tests and ad-hoc
runs work without it.
"""

from __future__ import annotations

import logging
import math
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from story_game.application.story_summary import MAX_INTERVAL, MIN_INTERVAL
from story_game.utils.logging.settings import LoggingMode, LoggingSettings

if TYPE_CHECKING:
    from .scene_image import SceneImageSettings


class AppConfigurationError(ValueError):
    """``configs/app.toml`` cannot safely describe the application settings."""


@dataclass(frozen=True, slots=True)
class StorySummarySettings:
    """How the summary-segment chain (TASK-032) is tuned.

    ``interval`` and ``context_segment_count`` are deliberately independent:
    ``interval`` governs how often the rare, batched summarization call runs
    (every N turns); ``context_segment_count`` governs how many of the
    resulting segments the cheap, per-turn narration context carries.
    A larger interval never adds segments; it only lengthens the verbatim
    turns (see ``SelectionBudget``).
    """

    interval: int = 5
    context_segment_count: int = 3

    def __post_init__(self) -> None:
        if not MIN_INTERVAL <= self.interval <= MAX_INTERVAL:
            raise ValueError(
                f"interval muss zwischen {MIN_INTERVAL} und {MAX_INTERVAL} liegen"
            )
        if self.context_segment_count < 0:
            raise ValueError("context_segment_count darf nicht negativ sein")


class TomlAppConfigurationLoader:
    """Load and validate the one project-owned ``configs/app.toml`` file."""

    def load_logging(self, path: str | Path) -> LoggingSettings:
        table = self._section(path, "logging")
        return self._logging(table, Path(path))

    def load_story_summary(self, path: str | Path) -> StorySummarySettings:
        table = self._section(path, "story_summary")
        return self._story_summary(table, Path(path))

    def load_extraction_parts(self, path: str | Path) -> int:
        """How many parallel calls a turn extraction uses (``[extraction] parts``)."""
        table = self._section(path, "extraction")
        _keys(table, {"parts"}, "extraction", Path(path))
        parts = table.get("parts", 3)
        if type(parts) is not int or parts not in (1, 2, 3):
            raise AppConfigurationError(f"{path}: extraction.parts muss 1, 2 oder 3 sein")
        return parts

    def load_scene_image(self, path: str | Path) -> "SceneImageSettings":
        from .scene_image import parse_scene_image

        table = self._section(path, "scene_image")
        return parse_scene_image(table, Path(path))

    def _section(self, path: str | Path, name: str) -> dict[str, Any]:
        config_path = Path(path)
        if not config_path.exists():
            return {}
        try:
            document = tomllib.loads(config_path.read_text(encoding="utf-8"))
        except OSError as error:
            raise AppConfigurationError(
                f"Die Anwendungskonfiguration konnte nicht gelesen werden: {config_path}"
            ) from error
        except tomllib.TOMLDecodeError as error:
            raise AppConfigurationError(
                f"Die Anwendungskonfiguration ist kein gültiges TOML: {config_path}"
            ) from error
        _keys(document, {"logging", "story_summary", "scene_image", "extraction"}, "die Hauptkonfiguration", config_path)
        table = document.get(name, {})
        return _table(table, name, config_path)

    def _story_summary(
        self, table: dict[str, Any], path: Path
    ) -> StorySummarySettings:
        defaults = StorySummarySettings()
        _keys(table, {"interval", "context_segment_count"}, "story_summary", path)
        interval = table.get("interval", defaults.interval)
        if type(interval) is not int or not MIN_INTERVAL <= interval <= MAX_INTERVAL:
            raise AppConfigurationError(
                f"{path}: story_summary.interval muss eine ganze Zahl von"
                f" {MIN_INTERVAL} bis {MAX_INTERVAL} sein"
            )
        context_segment_count = table.get(
            "context_segment_count", defaults.context_segment_count
        )
        if isinstance(context_segment_count, bool) or not isinstance(
            context_segment_count, int
        ):
            raise AppConfigurationError(
                f"{path}: story_summary.context_segment_count muss eine ganze Zahl sein"
            )
        if context_segment_count < 0:
            raise AppConfigurationError(
                f"{path}: story_summary.context_segment_count darf nicht negativ sein"
            )
        return StorySummarySettings(
            interval=interval, context_segment_count=context_segment_count
        )

    def _logging(self, table: dict[str, Any], path: Path) -> LoggingSettings:
        defaults = LoggingSettings()
        _keys(
            table,
            {
                "mode",
                "level",
                "file_path",
                "file_max_bytes",
                "file_backup_count",
                "analysis_file_path",
                "analysis_file_max_bytes",
                "analysis_file_backup_count",
                "content_file_path",
                "content_file_max_bytes",
                "content_file_backup_count",
            },
            "logging",
            path,
        )

        mode_value = table.get("mode", defaults.mode.value)
        if not isinstance(mode_value, str):
            raise AppConfigurationError(f"{path}: logging.mode muss Text sein")
        try:
            mode = LoggingMode(mode_value.strip().lower())
        except ValueError as error:
            raise AppConfigurationError(
                f"{path}: logging.mode ist unbekannt: {mode_value!r} "
                f"(erwartet: {', '.join(m.value for m in LoggingMode)})"
            ) from error

        level = table.get("level", defaults.level)
        if not isinstance(level, str) or not level.strip():
            raise AppConfigurationError(f"{path}: logging.level muss nichtleerer Text sein")
        level = level.strip()
        if level.upper() not in logging.getLevelNamesMapping():
            raise AppConfigurationError(f"{path}: logging.level ist unbekannt: {level!r}")

        def file_path(key: str, default: str | None) -> str | None:
            return _optional_path(table, key, default, path)

        def number(key: str, default: int) -> int:
            return _positive_int(table.get(key, default), f"logging.{key}", path)

        return LoggingSettings(
            level=level,
            mode=mode,
            file_path=file_path("file_path", defaults.file_path),
            file_max_bytes=number("file_max_bytes", defaults.file_max_bytes),
            file_backup_count=number("file_backup_count", defaults.file_backup_count),
            analysis_file_path=file_path("analysis_file_path", defaults.analysis_file_path),
            analysis_file_max_bytes=number(
                "analysis_file_max_bytes", defaults.analysis_file_max_bytes
            ),
            analysis_file_backup_count=number(
                "analysis_file_backup_count", defaults.analysis_file_backup_count
            ),
            content_file_path=file_path("content_file_path", defaults.content_file_path),
            content_file_max_bytes=number(
                "content_file_max_bytes", defaults.content_file_max_bytes
            ),
            content_file_backup_count=number(
                "content_file_backup_count", defaults.content_file_backup_count
            ),
        )


def resolve_logging_settings(config_path: str | Path) -> LoggingSettings:
    """``configs/app.toml`` unter den Umgebungsvariablen ``STORY_GAME_LOG_*``.

    Vorrang: Umgebungsvariablen (falls gesetzt) vor der Datei vor dem
    festen Standard. Eine fehlende Datei ist kein Fehler.
    """

    file_settings = TomlAppConfigurationLoader().load_logging(config_path)
    return LoggingSettings.from_environment(base=file_settings)


def _optional_path(
    table: dict[str, Any], key: str, default: str | None, path: Path
) -> str | None:
    value = table.get(key, default)
    if value is not None and (not isinstance(value, str) or not value.strip()):
        raise AppConfigurationError(
            f"{path}: logging.{key} muss nichtleerer Text oder unbelegt sein"
        )
    return value


def _table(value: Any, key: str, path: Path) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise AppConfigurationError(f"{path}: {key} muss eine Tabelle sein")
    return value


def _keys(document: dict[str, Any], allowed: set[str], label: str, path: Path) -> None:
    unknown = set(document) - allowed
    if unknown:
        names = ", ".join(sorted(unknown))
        raise AppConfigurationError(f"{path}: Unbekannte Felder in {label}: {names}")


def _positive_int(value: Any, label: str, path: Path) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AppConfigurationError(f"{path}: {label} muss eine positive ganze Zahl sein")
    if not math.isfinite(value) or value <= 0:
        raise AppConfigurationError(f"{path}: {label} muss eine positive ganze Zahl sein")
    return value


__all__ = [
    "AppConfigurationError",
    "TomlAppConfigurationLoader",
    "resolve_logging_settings",
]
