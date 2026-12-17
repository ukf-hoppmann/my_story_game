from __future__ import annotations

import json
from pathlib import Path

from tools.llm_log_report import format_report, log_files, main, read_events, summarize


def call(**fields: object) -> dict[str, object]:
    base = {
        "event": "llm.call",
        "call_type": "story_generation",
        "model": "qwen",
        "result": "ok",
        "duration_ms": 1000,
        "prompt_tokens": 100,
        "completion_tokens": 50,
        "reasoning_tokens": 10,
    }
    return base | fields


def write(path: Path, entries: list[object]) -> None:
    path.write_text(
        "\n".join(e if isinstance(e, str) else json.dumps(e) for e in entries) + "\n",
        encoding="utf-8",
    )


def test_summary_groups_by_call_type_and_model() -> None:
    events = [
        call(),
        call(duration_ms=3000, prompt_tokens=300),
        call(result="error", error_kind="incomplete", duration_ms=2000),
        call(call_type="turn_extraction"),
        {"event": "llm.response_invalid", "call_type": "story_generation", "model": "qwen"},
        {"event": "something_else"},
    ]

    report = summarize(events)

    group = report[("story_generation", "qwen")]
    assert group.calls == 3
    assert dict(group.failures) == {"incomplete": 1}
    assert group.invalid_responses == 1
    assert max(group.durations_ms) == 3000
    assert report[("turn_extraction", "qwen")].calls == 1
    text = format_report(report)
    assert "Aufrufe: 3  Fehlschläge: 1 (33%)" in text
    assert "incomplete: 1" in text
    assert "Dauer ms: Ø 2000  max 3000" in text
    assert "Prompt 167" in text


def test_rotated_files_are_read_oldest_first_and_bad_lines_are_skipped(tmp_path: Path) -> None:
    log = tmp_path / "story-game.log"
    write(log, [call(duration_ms=3), "kein json"])
    write(tmp_path / "story-game.log.1", [call(duration_ms=2)])
    write(tmp_path / "story-game.log.2", [call(duration_ms=1)])
    (tmp_path / "story-game.log.bak").write_text("x")

    files = log_files(log)
    events = list(read_events(files))

    assert [f.name for f in files] == ["story-game.log.2", "story-game.log.1", "story-game.log"]
    assert [e["duration_ms"] for e in events] == [1, 2, 3]


def test_main_prints_the_report_and_reports_a_missing_log(
    tmp_path: Path, capsys
) -> None:
    log = tmp_path / "story-game.log"
    assert main([str(log)]) == 1

    write(log, [call()])
    assert main([str(log)]) == 0
    assert "story_generation | qwen" in capsys.readouterr().out


def test_empty_log_says_so() -> None:
    assert "Keine LLM-Aufrufe" in format_report(summarize([]))
