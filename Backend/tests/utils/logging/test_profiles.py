from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest

from story_game.utils.logging.profiles import build_log_router
from story_game.utils.logging.router import LogChannel, LogLevel
from story_game.utils.logging.settings import LoggingMode, LoggingSettings


def _settings(tmp_path: Path, mode: LoggingMode) -> LoggingSettings:
    return LoggingSettings(
        mode=mode,
        file_path=str(tmp_path / "story-game.log"),
        analysis_file_path=str(tmp_path / "story-game.debug.jsonl"),
        content_file_path=str(tmp_path / "story-game.content.jsonl"),
    )


def _lines(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_prod_has_only_the_operational_channel(tmp_path: Path) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.PROD), install_bridge=False)

    assert router.has_sinks(LogChannel.OPERATIONAL)
    assert not router.has_sinks(LogChannel.ANALYSIS)
    assert not router.has_sinks(LogChannel.CONTENT)


def test_prod_writes_no_debug_files(tmp_path: Path) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.PROD), install_bridge=False)

    router.emit(LogChannel.OPERATIONAL, "e", LogLevel.INFO)
    router.emit(LogChannel.ANALYSIS, "a", LogLevel.DEBUG)
    router.emit(LogChannel.CONTENT, "c", LogLevel.DEBUG, text="prose")

    assert (tmp_path / "story-game.log").exists()
    assert not (tmp_path / "story-game.debug.jsonl").exists()
    assert not (tmp_path / "story-game.content.jsonl").exists()


def test_debug_has_all_channels_and_json_files(tmp_path: Path) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.DEBUG), install_bridge=False)

    router.emit(LogChannel.OPERATIONAL, "e", LogLevel.INFO)
    router.emit(LogChannel.ANALYSIS, "a", LogLevel.DEBUG, n=1)
    router.emit(LogChannel.CONTENT, "c", LogLevel.DEBUG, text="prose")

    assert _lines(tmp_path / "story-game.log")[0]["event"] == "e"
    assert _lines(tmp_path / "story-game.debug.jsonl")[0]["n"] == 1
    assert _lines(tmp_path / "story-game.content.jsonl")[0]["text"] == "prose"


def test_debug_mode_ignores_level_for_channel_choice_but_level_filters(
    tmp_path: Path,
) -> None:
    settings = LoggingSettings(
        mode=LoggingMode.PROD, level="ERROR", file_path=str(tmp_path / "x.log")
    )
    router = build_log_router(settings, install_bridge=False)

    router.emit(LogChannel.OPERATIONAL, "info", LogLevel.INFO)
    router.emit(LogChannel.OPERATIONAL, "err", LogLevel.ERROR)

    assert [e["event"] for e in _lines(tmp_path / "x.log")] == ["err"]


def test_missing_paths_disable_the_file_sinks(tmp_path: Path) -> None:
    settings = LoggingSettings(
        mode=LoggingMode.DEBUG,
        file_path=None,
        analysis_file_path=None,
        content_file_path=None,
    )
    router = build_log_router(settings, install_bridge=False)

    assert not router.has_sinks(LogChannel.ANALYSIS)
    assert not router.has_sinks(LogChannel.CONTENT)


def test_bridge_routes_foreign_logs_into_the_operational_channel(
    tmp_path: Path,
) -> None:
    build_log_router(_settings(tmp_path, LoggingMode.PROD))

    logging.getLogger("uvicorn.error").warning("Server fehlerhaft")
    logging.getLogger("httpx").info("HTTP Request: GET x")

    entries = _lines(tmp_path / "story-game.log")
    assert [e["event"] for e in entries] == ["Server fehlerhaft"]
    assert entries[0]["level"] == "warning"
    assert entries[0]["logger"] == "uvicorn.error"


@pytest.mark.parametrize("mode", [LoggingMode.PROD, LoggingMode.DEBUG])
def test_httpx_only_logs_from_warning(mode: LoggingMode, tmp_path: Path) -> None:
    build_log_router(_settings(tmp_path, mode))

    assert logging.getLogger("httpx").level == logging.WARNING


def test_files_contain_no_ansi_in_debug(tmp_path: Path) -> None:
    router = build_log_router(_settings(tmp_path, LoggingMode.DEBUG), install_bridge=False)
    router.emit(LogChannel.OPERATIONAL, "e", LogLevel.WARNING)

    assert "\x1b" not in (tmp_path / "story-game.log").read_text(encoding="utf-8")
