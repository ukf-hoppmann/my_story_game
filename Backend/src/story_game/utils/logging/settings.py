"""Logging-Einstellungen: der Logmodus wählt das Profil, das Level filtert nur."""

from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass
from enum import StrEnum


class LoggingMode(StrEnum):
    PROD = "prod"
    DEBUG = "debug"


@dataclass(frozen=True, slots=True)
class LoggingSettings:
    """Effektive Logging-Konfiguration (Datei, dann Umgebungsvariablen)."""

    level: str = "INFO"
    mode: LoggingMode = LoggingMode.PROD
    file_path: str | None = "logs/story-game.log"
    file_max_bytes: int = 10_485_760
    file_backup_count: int = 5
    analysis_file_path: str | None = "logs/story-game.debug.jsonl"
    analysis_file_max_bytes: int = 10_485_760
    analysis_file_backup_count: int = 5
    content_file_path: str | None = "logs/story-game.content.jsonl"
    content_file_max_bytes: int = 52_428_800
    content_file_backup_count: int = 5

    @classmethod
    def from_environment(cls, base: LoggingSettings | None = None) -> LoggingSettings:
        """``STORY_GAME_LOG_LEVEL``/``STORY_GAME_LOG_MODE`` überschreiben ``base``,
        aber nur, wenn sie gesetzt sind."""

        defaults = base or cls()
        level = os.environ.get("STORY_GAME_LOG_LEVEL", defaults.level)
        mode_value = os.environ.get("STORY_GAME_LOG_MODE")
        if mode_value is None:
            mode = defaults.mode
        else:
            try:
                mode = LoggingMode(mode_value.strip().lower())
            except ValueError as error:
                raise ValueError(
                    f"Unbekannter STORY_GAME_LOG_MODE: {mode_value!r} "
                    f"(erwartet: {', '.join(m.value for m in LoggingMode)})"
                ) from error
        return dataclasses.replace(defaults, level=level, mode=mode)


__all__ = ["LoggingMode", "LoggingSettings"]
