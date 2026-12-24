"""Tests for ``story-starter export``."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import pytest

from tools.story_starter.cli import build_parser
from tools.story_starter.compose import ComposeError
from tools.story_starter import export

RUN_ID = "11111111-1111-1111-1111-111111111111"
OTHER_ID = "22222222-2222-2222-2222-222222222222"


def _run_row(run_id: str, **changes: object) -> dict[str, object]:
    row: dict[str, object] = {
        "run_id": run_id,
        "name": "Die Mine",
        "status": "active",
        "turns": 42,
        "created_at": "2026-12-20T19:03:00+00:00",
        "updated_at": "2026-12-23T22:41:00+00:00",
        "start_prompt": "Du bist\nein Schürfer",
        "last_input": "ich gehe zurück",
    }
    row.update(changes)
    return row


class _Database:
    """Answers the three psql scripts the export sends."""

    def __init__(self, root: Path, runs: list[dict[str, object]]) -> None:
        self.config = type("Config", (), {"repository_root": root})()
        self.runs = runs
        self.scripts: list[str] = []

    def run(self, arguments, *, capture_output=False, input=None):
        assert arguments[:3] == ["exec", "-T", "postgres"]
        self.scripts.append(input)
        if "information_schema" in input:
            output = json.dumps(
                [
                    ["game_run_members", "run_id"],
                    ["game_run_members", "subject"],
                    ["image_models", "model_key"],
                    ["llm_task_settings", "created_by"],
                    ["scene_images", "run_id"],
                    ["scene_images", "image"],
                ]
            )
        elif "COPY" in input:
            output = "".join(
                f"{line.removeprefix(chr(92) + 'echo ')}\ncolumn\nvalue\n"
                for line in input.splitlines()
                if line.startswith("\\echo ")
            )
        else:
            output = json.dumps(self.runs)
        return subprocess.CompletedProcess(arguments, 0, stdout=output, stderr="")


def _project(root: Path) -> None:
    logs = root / "Backend" / "logs"
    logs.mkdir(parents=True)
    (logs / "story-game.log").write_text("betrieb")
    (logs / "story-game.content.jsonl.1").write_text("alt")
    (logs / "other.log").write_text("fremd")
    configs = root / "Backend" / "configs"
    configs.mkdir()
    (configs / "app.toml").write_text("[logging]")
    (configs / "llm.secrets.toml").write_text("geheim")


def test_listing_distinguishes_runs_with_the_same_name(tmp_path: Path) -> None:
    runs = export.list_runs(_Database(tmp_path, [_run_row(RUN_ID), _run_row(OTHER_ID, turns=0, last_input=None)]))

    text = export.format_runs(runs, width=130)

    lines = text.splitlines()
    assert {len(line) for line in lines} == {len(lines[0])} and len(lines[0]) <= 130
    assert "│ Nr │ Name" in lines[1] and "Letzte Eingabe" in lines[1]
    assert "│ 1  │ Die Mine │ active" in text and "│ 2  │ Die Mine │" in text
    assert "Du bist ein Schürfer" in text
    assert "ich gehe zurück" in text
    assert RUN_ID not in text


def test_listing_cuts_long_texts_to_two_lines_per_row(tmp_path: Path) -> None:
    run = export.RunSummary.from_row(_run_row(RUN_ID, start_prompt="Wort " * 200))

    rows = export.format_runs([run], width=100).splitlines()

    assert len(rows) == 6
    assert "…" in rows[4]


def test_export_writes_story_rows_logs_and_config_without_secrets(tmp_path: Path) -> None:
    _project(tmp_path)
    database = _Database(tmp_path, [_run_row(RUN_ID, name="Die Mine / 2")])
    run = export.list_runs(database)[0]

    archive = export.export_run(database, run, now=datetime(2026, 12, 24, 10, 0, 5))

    assert archive == tmp_path / "Backend" / "logs" / "exports" / "Die-Mine-2-20261224-100005.zip"
    with ZipFile(archive) as content:
        assert sorted(content.namelist()) == [
            "config/app.toml",
            "db/game_run_members.csv",
            "db/llm_task_settings.csv",
            "db/scene_images.csv",
            "info.json",
            "logs/story-game.content.jsonl.1",
            "logs/story-game.log",
        ]
        assert content.read("db/scene_images.csv").decode() == "column\nvalue\n"
        assert json.loads(content.read("info.json"))["run_id"] == RUN_ID


def test_export_filters_by_run_pseudonymizes_players_and_skips_images(tmp_path: Path) -> None:
    database = _Database(tmp_path, [_run_row(RUN_ID)])

    export.export_run(database, export.list_runs(database)[0], now=datetime(2026, 12, 24))

    script = database.scripts[-1]
    assert "REPEATABLE READ READ ONLY" in script
    assert f'FROM "scene_images" WHERE run_id = \'{RUN_ID}\'' in script
    assert 'md5("subject")' in script and 'md5("created_by")' in script
    assert '"image"' not in script
    assert "image_models" not in script


def test_selection_defaults_to_the_first_run_and_rejects_unknown_numbers() -> None:
    runs = [export.RunSummary.from_row(_run_row(RUN_ID)), export.RunSummary.from_row(_run_row(OTHER_ID))]

    assert export.select_run(runs, None, ask=lambda _: "").run_id == RUN_ID
    assert export.select_run(runs, None, ask=lambda _: "2").run_id == OTHER_ID
    assert export.select_run(runs, 2, ask=None).run_id == OTHER_ID
    for number in (0, 3):
        with pytest.raises(ComposeError, match="1 bis 2"):
            export.select_run(runs, number, ask=None)
    with pytest.raises(ComposeError, match="--nr"):
        export.select_run(runs, None, ask=None)


def test_parser_accepts_the_run_number() -> None:
    assert build_parser().parse_args(["export", "--nr", "3"]).nr == 3
