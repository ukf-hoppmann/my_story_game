from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from tools.content_log_view import indent_repr, main

SRC = Path(__file__).resolve().parents[2] / "Backend" / "src"


def entry(event: str, n: int = 1, **fields: object) -> dict[str, object]:
    base = {
        "event": event,
        "level": "DEBUG",
        "timestamp": f"2026-12-18T10:00:0{n}+00:00",
        "content_id": f"c{n}",
        "request_id": "req1",
        "run_id": "run1",
        "input_id": "in1",
        "call_id": f"call{n}",
    }
    return base | fields


def write(path: Path, entries: list[object]) -> Path:
    path.write_text(
        "\n".join(e if isinstance(e, str) else json.dumps(e) for e in entries) + "\n",
        encoding="utf-8",
    )
    return path


def run(capsys: pytest.CaptureFixture[str], *args: object) -> tuple[int, str, str]:
    code = main([str(a) for a in args])
    out = capsys.readouterr()
    return code, out.out, out.err


REQUEST = entry(
    "openai_compatible.request",
    payload={
        "model": "qwen",
        "temperature": 0.7,
        "messages": [
            {"role": "system", "content": "Zeile eins\nZeile zwei"},
            {"role": "user", "content": "Hallo\nWelt"},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "turn", "schema": {"type": "object", "x": 1}},
        },
    },
)

inner = json.dumps({"narration": "Es regnet."})
RESPONSE = entry(
    "openai_compatible.raw_response",
    2,
    status_code=200,
    body=json.dumps(
        {
            "choices": [
                {"message": {"content": inner, "reasoning_content": "denke\nnach"}}
            ],
            "usage": {"prompt_tokens": 5, "completion_tokens": 7},
        }
    ),
)


def test_request_shows_roles_newlines_and_schema_summary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = write(tmp_path / "c.jsonl", [REQUEST])
    code, out, _ = run(capsys, f)
    assert code == 0
    assert "call_id=call1" in out and "run_id=run1" in out and "content_id=c1" in out
    assert "openai_compatible.request" in out
    assert "model=qwen" in out and "temperature=0.7" in out
    assert "── system ──\nZeile eins\nZeile zwei" in out
    assert "── user ──\nHallo\nWelt" in out
    assert re.search(r"Schema: turn, \d+ Zeichen", out)
    assert '"x": 1' not in out
    _, out2, _ = run(capsys, f, "--schema")
    assert '"x": 1' in out2


def test_raw_response_unpacks_double_wrapped_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = write(tmp_path / "c.jsonl", [RESPONSE])
    _, out, _ = run(capsys, f)
    assert "200" in out
    assert '{\n  "narration": "Es regnet."\n}' in out
    assert "Reasoning" in out and "denke\nnach" in out
    assert "prompt_tokens=5" in out and "completion_tokens=7" in out


def test_raw_response_non_json_body(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    e = entry("openai_compatible.raw_response", status_code=502, body="Bad\nGateway")
    _, out, _ = run(capsys, write(tmp_path / "c.jsonl", [e]))
    assert "502" in out and "Bad\nGateway" in out


def test_generic_fields_repr_json_and_unknown_kind(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    e = entry(
        "something.new",
        text="a\nb",
        system_prompts=["p1\nx", "p2"],
        world_state='{"a": 1}',
        candidate="Cand(name='A, B', items=[1, 2], inner=In(x=1))",
        data={"k": [1, 2]},
    )
    _, out, _ = run(capsys, write(tmp_path / "c.jsonl", [e]))
    assert "something.new" in out
    assert "a\nb" in out and "p1\nx" in out
    assert '{\n  "a": 1\n}' in out
    assert "name='A, B'" in out
    assert "\n  items=[" in out
    assert '"k": [' in out


def test_indent_repr_respects_quotes_and_empty() -> None:
    assert indent_repr("A(x='(,)', y=[])") == "A(\n  x='(,)',\n  y=[]\n)"


def test_filters(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    es = [
        entry("a.one", 1, run_id="r1", input_id="i1", request_id="q1"),
        entry("b.two", 2, run_id="r2", input_id="i2", request_id="q2"),
        entry("c.three", 3, run_id="r2", input_id="i3", request_id="q3"),
    ]
    f = write(tmp_path / "c.jsonl", es)

    def kinds(*a: object) -> list[str]:
        _, out, _ = run(capsys, f, "--list", *a)
        return [k for k in ("a.one", "b.two", "c.three") if k in out]

    assert kinds("--run-id", "r2") == ["b.two", "c.three"]
    assert kinds("--call-id", "call1") == ["a.one"]
    assert kinds("--input-id", "i3") == ["c.three"]
    assert kinds("--request-id", "q2") == ["b.two"]
    assert kinds("--content-id", "c2") == ["b.two"]
    assert kinds("--kind", "one", "--kind", "three") == ["a.one", "c.three"]
    assert kinds("--last", "2") == ["b.two", "c.three"]
    assert kinds("--run-id", "r2", "--last", "1") == ["c.three"]
    assert kinds("--run-id", "r") == []


def test_list_is_one_line_per_entry(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = write(tmp_path / "c.jsonl", [REQUEST, RESPONSE])
    _, out, _ = run(capsys, f, "--list")
    lines = out.strip().splitlines()
    assert len(lines) == 2 and "Zeile eins" not in out


def test_markdown_with_backticks_in_content(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    e = entry("x.y", text="vor\n```python\ncode\n```\nnach")
    out_file = tmp_path / "out.md"
    code, out, _ = run(
        capsys, write(tmp_path / "c.jsonl", [e]), "--format", "markdown", "-o", out_file
    )
    assert code == 0 and out == ""
    md = out_file.read_text(encoding="utf-8")
    assert md.startswith("## ") or "\n## " in md
    assert "````\nvor\n```python" in md and "nach\n````" in md


def test_broken_line_is_skipped_with_notice(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = write(tmp_path / "c.jsonl", [entry("a.one", 1), "{kaputt", entry("b.two", 2)])
    code, out, err = run(capsys, f)
    assert code == 0
    assert "a.one" in out and "b.two" in out
    assert "Zeile 2: kein JSON" in err


def test_missing_fields_do_not_break(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = write(
        tmp_path / "c.jsonl",
        [{"event": "openai_compatible.request"}, {"event": "openai_compatible.raw_response"}, {}],
    )
    assert run(capsys, f)[0] == 0


def test_rotated_files_oldest_first(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base = tmp_path / "c.jsonl"
    write(base, [entry("k.newest", 1)])
    write(tmp_path / "c.jsonl.1", [entry("k.middle", 1)])
    write(tmp_path / "c.jsonl.2", [entry("k.oldest", 1)])
    _, out, _ = run(capsys, base, "--list")
    assert out.index("k.oldest") < out.index("k.middle") < out.index("k.newest")


def test_max_chars_truncates(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = write(tmp_path / "c.jsonl", [entry("x.y", text="A" * 500)])
    _, out, _ = run(capsys, f, "--max-chars", "20")
    assert "A" * 20 in out and "A" * 21 not in out and "gekürzt" in out
    _, full, _ = run(capsys, f)
    assert "A" * 500 in full


def test_missing_file_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(capsys, tmp_path / "nope.jsonl")
    assert code == 2 and "nope.jsonl" in err


def test_backend_does_not_import_tools() -> None:
    pattern = re.compile(r"^\s*(import tools\b|from tools\b)", re.MULTILINE)
    offenders = [
        str(p) for p in SRC.rglob("*.py") if pattern.search(p.read_text(encoding="utf-8"))
    ]
    assert offenders == []
