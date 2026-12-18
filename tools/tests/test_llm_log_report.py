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


def shape(**fields: object) -> dict[str, object]:
    base: dict[str, object] = {
        "event": "llm.reasoning_shape",
        "schema_name": "turn_extraction",
        "chars": 1000,
        "repeated_share": 0.2,
        "repeated_shingle_share": 0.4,
        "revision_markers": {"total": 4, "by_word": {"wait": 4}},
        "json_drafts": 2,
        "schema_keys": {"evidence": 5, "added_links": 3},
        "quarters": [
            {"repeated_share": 0.0, "handles": 1},
            {"repeated_share": 0.1, "handles": 2},
            {"repeated_share": 0.3, "handles": 3},
            {"repeated_share": 0.6, "handles": 4},
        ],
    }
    return base | fields


def test_reasoning_summary_groups_by_schema_name() -> None:
    from tools.llm_log_report import format_reasoning_report, summarize_reasoning

    events = [
        shape(),
        shape(chars=3000, repeated_share=0.4, json_drafts=0,
              schema_keys={"evidence": 1, "new_entities": 9, "a": 1, "b": 1, "c": 1, "d": 1}),
        shape(schema_name=None, chars=10),
        call(),
    ]

    report = summarize_reasoning(events)

    group = report["turn_extraction"]
    assert group.lines == 2
    assert report["unstructured"].lines == 1
    text = format_reasoning_report(report)
    assert "turn_extraction" in text
    assert "Zeilen: 2" in text
    assert "chars Ø 2000" in text
    assert "repeated_share Ø 0.30" in text
    assert "json_drafts Ø 1.0" in text
    assert "revision_markers Ø 4.0" in text
    assert "new_entities: 9" in text
    # nur die fünf häufigsten Schlüssel
    assert text.count("evidence: 6") == 1
    assert "d: 1" not in text
    assert "Viertel" in text and "0.00 → 0.10 → 0.30 → 0.60" in text


def test_main_adds_the_analysis_part_and_works_without_the_file(
    tmp_path: Path, capsys
) -> None:
    log = tmp_path / "story-game.log"
    analysis = tmp_path / "story-game.debug.jsonl"
    write(log, [call()])

    assert main([str(log), "--analysis", str(analysis)]) == 0
    without = capsys.readouterr().out
    assert "llm.reasoning_shape" not in without and "Denken" not in without

    write(tmp_path / "story-game.debug.jsonl.1", [shape(chars=100)])
    write(analysis, [shape(chars=300), {"event": "llm.request_shape"}])
    assert main([str(log), "--analysis", str(analysis)]) == 0
    output = capsys.readouterr().out
    assert "story_generation | qwen" in output
    assert "Denken (llm.reasoning_shape)" in output
    assert "Zeilen: 2" in output and "chars Ø 200" in output
