from __future__ import annotations

from pathlib import Path

import pytest

from story_game.application.story_summary import MAX_INTERVAL, MIN_INTERVAL
from story_game.infrastructure.configuration.app_config import (
    AppConfigurationError,
    StorySummarySettings,
    resolve_logging_settings,
    TomlAppConfigurationLoader,
)
from story_game.utils.logging.settings import LoggingMode, LoggingSettings


def write_config(tmp_path: Path, document: str) -> Path:
    path = tmp_path / "app.toml"
    path.write_text(document, encoding="utf-8")
    return path


def test_a_missing_file_yields_the_hardcoded_defaults(tmp_path: Path) -> None:
    settings = TomlAppConfigurationLoader().load_logging(tmp_path / "does-not-exist.toml")

    assert settings == LoggingSettings()


def test_a_valid_file_is_parsed_completely(tmp_path: Path) -> None:
    path = write_config(
        tmp_path,
        """
        [logging]
        mode = "debug"
        level = "WARNING"
        file_path = "logs/custom.log"
        file_max_bytes = 2048
        file_backup_count = 2
        """,
    )

    settings = TomlAppConfigurationLoader().load_logging(path)

    assert settings == LoggingSettings(
        level="WARNING",
        mode=LoggingMode.DEBUG,
        file_path="logs/custom.log",
        file_max_bytes=2048,
        file_backup_count=2,
    )


def test_an_empty_logging_table_yields_defaults(tmp_path: Path) -> None:
    path = write_config(tmp_path, "[logging]\n")

    settings = TomlAppConfigurationLoader().load_logging(path)

    assert settings == LoggingSettings()


def test_an_unknown_top_level_key_is_rejected(tmp_path: Path) -> None:
    path = write_config(tmp_path, "[unknown]\nfoo = 1\n")

    with pytest.raises(AppConfigurationError, match="Unbekannte Felder"):
        TomlAppConfigurationLoader().load_logging(path)


def test_an_unknown_logging_key_is_rejected(tmp_path: Path) -> None:
    path = write_config(tmp_path, "[logging]\nfoo = 1\n")

    with pytest.raises(AppConfigurationError, match="Unbekannte Felder"):
        TomlAppConfigurationLoader().load_logging(path)


def test_an_unknown_mode_is_rejected(tmp_path: Path) -> None:
    path = write_config(tmp_path, '[logging]\nmode = "verbose"\n')

    with pytest.raises(AppConfigurationError, match="logging.mode"):
        TomlAppConfigurationLoader().load_logging(path)


def test_an_unknown_level_is_rejected(tmp_path: Path) -> None:
    path = write_config(tmp_path, '[logging]\nlevel = "SUPER_LOUD"\n')

    with pytest.raises(AppConfigurationError, match="logging.level"):
        TomlAppConfigurationLoader().load_logging(path)


@pytest.mark.parametrize("value", [0, -1, 1.5, "big"])
def test_a_non_positive_file_max_bytes_is_rejected(tmp_path: Path, value: object) -> None:
    path = write_config(tmp_path, f"[logging]\nfile_max_bytes = {value!r}\n")

    with pytest.raises(AppConfigurationError, match="file_max_bytes"):
        TomlAppConfigurationLoader().load_logging(path)


def test_invalid_toml_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "app.toml"
    path.write_text("not valid toml [[[", encoding="utf-8")

    with pytest.raises(AppConfigurationError, match="kein gültiges TOML"):
        TomlAppConfigurationLoader().load_logging(path)


def test_logging_debug_file_settings_are_loaded(tmp_path: Path) -> None:
    path = write_config(
        tmp_path,
        """
        [logging]
        analysis_file_path = "a.jsonl"
        analysis_file_max_bytes = 100
        analysis_file_backup_count = 1
        content_file_path = "c.jsonl"
        content_file_max_bytes = 200
        content_file_backup_count = 2
        """,
    )

    settings = TomlAppConfigurationLoader().load_logging(path)

    assert settings.analysis_file_path == "a.jsonl"
    assert settings.analysis_file_max_bytes == 100
    assert settings.analysis_file_backup_count == 1
    assert settings.content_file_path == "c.jsonl"
    assert settings.content_file_max_bytes == 200
    assert settings.content_file_backup_count == 2


def test_logging_defaults_for_the_debug_files() -> None:
    settings = LoggingSettings()

    assert settings.analysis_file_path == "logs/story-game.debug.jsonl"
    assert settings.content_file_path == "logs/story-game.content.jsonl"
    assert settings.content_file_max_bytes == 52_428_800
    assert settings.content_file_backup_count == 5


def test_logging_rejects_a_non_positive_content_size(tmp_path: Path) -> None:
    path = write_config(tmp_path, "[logging]\ncontent_file_max_bytes = 0\n")

    with pytest.raises(AppConfigurationError):
        TomlAppConfigurationLoader().load_logging(path)


def test_resolve_uses_the_file_when_no_environment_variable_is_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("STORY_GAME_LOG_MODE", raising=False)
    monkeypatch.delenv("STORY_GAME_LOG_LEVEL", raising=False)
    path = write_config(tmp_path, '[logging]\nmode = "debug"\n')

    assert resolve_logging_settings(path).mode is LoggingMode.DEBUG


def test_resolve_lets_the_environment_variable_override_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("STORY_GAME_LOG_MODE", "prod")
    monkeypatch.delenv("STORY_GAME_LOG_LEVEL", raising=False)
    path = write_config(tmp_path, '[logging]\nmode = "debug"\n')

    assert resolve_logging_settings(path).mode is LoggingMode.PROD


def test_resolve_falls_back_to_defaults_without_a_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("STORY_GAME_LOG_MODE", raising=False)
    monkeypatch.delenv("STORY_GAME_LOG_LEVEL", raising=False)

    assert resolve_logging_settings(tmp_path / "missing.toml") == LoggingSettings()


def test_extraction_parts_default_to_three(tmp_path) -> None:
    assert TomlAppConfigurationLoader().load_extraction_parts(tmp_path / "none.toml") == 3


@pytest.mark.parametrize("value", ["0", "4", '"3"', "true"])
def test_other_extraction_parts_are_rejected(tmp_path, value) -> None:
    path = tmp_path / "app.toml"
    path.write_text(f"[extraction]\nparts = {value}\n", encoding="utf-8")

    with pytest.raises(AppConfigurationError):
        TomlAppConfigurationLoader().load_extraction_parts(path)


@pytest.mark.parametrize("value", ["0", "21", "-1", '"5"', "true"])
def test_a_summary_interval_outside_the_allowed_range_is_rejected(
    tmp_path: Path, value: str
) -> None:
    path = write_config(tmp_path, f"[story_summary]\ninterval = {value}\n")

    with pytest.raises(AppConfigurationError) as raised:
        TomlAppConfigurationLoader().load_story_summary(path)

    assert str(raised.value) == (
        f"{path}: story_summary.interval muss eine ganze Zahl von 1 bis 20 sein"
    )


@pytest.mark.parametrize("value", [MIN_INTERVAL, MAX_INTERVAL])
def test_the_limits_of_the_summary_interval_are_accepted(
    tmp_path: Path, value: int
) -> None:
    path = write_config(tmp_path, f"[story_summary]\ninterval = {value}\n")

    assert TomlAppConfigurationLoader().load_story_summary(path).interval == value


@pytest.mark.parametrize("value", [MIN_INTERVAL - 1, MAX_INTERVAL + 1])
def test_the_summary_settings_keep_the_allowed_range(value: int) -> None:
    with pytest.raises(ValueError):
        StorySummarySettings(interval=value)


def test_without_a_value_the_story_is_summarized_every_five_turns() -> None:
    assert StorySummarySettings().interval == 5


def test_the_shipped_configuration_summarizes_every_five_turns() -> None:
    path = Path(__file__).resolve().parents[3] / "configs" / "app.toml"

    assert TomlAppConfigurationLoader().load_story_summary(path).interval == 5
