from __future__ import annotations

import io
import json
import re
from pathlib import Path

from story_game.utils.logging.sinks import (
    JsonlFileSink,
    MemorySink,
    StdoutFormat,
    StdoutSink,
)

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def test_jsonl_file_sink_writes_one_json_line_per_entry(tmp_path: Path) -> None:
    sink = JsonlFileSink(tmp_path / "sub" / "a.jsonl", max_bytes=10_000, backups=1)
    sink.write({"event": "a", "n": 1})
    sink.write({"event": "ä", "n": 2})
    sink.close()

    lines = (tmp_path / "sub" / "a.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == [
        {"event": "a", "n": 1},
        {"event": "ä", "n": 2},
    ]


def test_jsonl_file_sink_rotates(tmp_path: Path) -> None:
    path = tmp_path / "r.jsonl"
    sink = JsonlFileSink(path, max_bytes=200, backups=2)
    for index in range(30):
        sink.write({"event": "x", "payload": "p" * 40, "i": index})
    sink.close()

    assert path.exists()
    assert (tmp_path / "r.jsonl.1").exists()
    assert not (tmp_path / "r.jsonl.3").exists()
    for file in tmp_path.iterdir():
        for line in file.read_text(encoding="utf-8").splitlines():
            json.loads(line)


def test_files_contain_no_ansi_codes(tmp_path: Path) -> None:
    sink = JsonlFileSink(tmp_path / "c.jsonl", max_bytes=10_000, backups=1)
    sink.write({"event": "e", "level": "warning"})
    sink.close()

    assert not ANSI.search((tmp_path / "c.jsonl").read_text(encoding="utf-8"))


def test_unserializable_values_are_written_as_text(tmp_path: Path) -> None:
    sink = JsonlFileSink(tmp_path / "u.jsonl", max_bytes=10_000, backups=1)
    sink.write({"event": "e", "obj": Path("x")})
    sink.close()

    assert json.loads((tmp_path / "u.jsonl").read_text())["obj"] == "x"


def test_stdout_sink_json() -> None:
    stream = io.StringIO()
    StdoutSink(StdoutFormat.JSON, stream).write({"event": "e", "k": 1})

    assert json.loads(stream.getvalue()) == {"event": "e", "k": 1}


def test_stdout_sink_console_is_readable_and_plain() -> None:
    stream = io.StringIO()
    StdoutSink(StdoutFormat.CONSOLE, stream).write(
        {"timestamp": "t", "level": "info", "event": "llm.call", "k": 1}
    )

    assert stream.getvalue() == "t info llm.call k=1\n"
    assert not ANSI.search(stream.getvalue())


def test_memory_sink_collects_copies() -> None:
    sink = MemorySink()
    entry = {"event": "e"}
    sink.write(entry)
    entry["event"] = "changed"

    assert sink.entries == [{"event": "e"}]
