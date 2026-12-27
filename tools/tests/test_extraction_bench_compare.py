"""``compare``: Vorschläge zweier Varianten nebeneinander, lesbar, mit allen Lücken."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from story_game.infrastructure.llm.openai_compatible.models import ChatResponse

from tools.extraction_bench.cli import main
from tools.tests import extraction_bench_support as s


def content(bench_id: str, *answers: str | None, narration: str = s.NARRATION) -> dict[str, Any]:
    return {
        "event": "bench.content", "bench_id": bench_id,
        "calls": [
            {
                "step": "extraction", "answer": answer,
                "prompt": {"narration": narration, "world_state": s.projection().text},
            }
            for answer in answers
        ],
    }


def line(bench_id: str, variant: str, repeat: int = 1, error: str | None = None) -> dict[str, Any]:
    return {
        "event": "bench.run", "timestamp": f"2026-12-27T10:0{repeat}:00+00:00", "bench_id": bench_id,
        "run_id": s.RUN, "input_id": s.INPUT, "source_content_id": s.CONTENT,
        "variant": variant, "repeat": repeat, "limit_override": None,
        "result": {"valid": error is None, "error": error},
    }


def compare(tmp_path: Path, lines: list[Any], contents: list[Any], *extra: str) -> tuple[int, Path]:
    bench = s.write_jsonl(tmp_path / "bench.jsonl", lines)
    s.write_jsonl(tmp_path / "bench.content.jsonl", contents)
    code = main(["compare", "--variants", "V4,V5", "--bench", str(bench), *extra])
    return code, tmp_path / "compare-V4-V5.md"


def test_it_shows_the_narration_and_both_proposals_side_by_side_with_names(tmp_path: Path) -> None:
    maren, tavern = s.handle("Maren"), s.handle("Wirtshaus")
    left = s.answer(
        new_entities=[{"local_ref": "ne1", "kind": "item", "label": "Brotlaib", "evidence": s.QUOTE}],
        added_links=[{"source_ref": maren, "target_ref": "ne1", "kind": "possesses", "evidence": "x"}],
        removed_links=[{"handle": s.link_handle(s.MAREN, s.TAVERN), "evidence": "x"}],
        scene=[{"reference": tavern, "evidence": "x"}],
    )
    right = s.answer(
        new_entities=[{"local_ref": "n7", "kind": "item", "label": "Brotlaib", "evidence": s.QUOTE}],
        added_links=[{"source_ref": maren, "target_ref": "n7", "kind": "possesses", "evidence": "y"}],
        added_facts=[{"statement": "Brot | ist\nalt.", "subject_ref": tavern, "lifetime": "szene",
                      "evidence": "y"}],
        scene=[{"reference": tavern, "evidence": "y"}],
    )

    code, output = compare(tmp_path, [line("a", "V4"), line("b", "V5")], [content("a", left), content("b", right)])

    text = output.read_text(encoding="utf-8")
    assert code == 0
    assert s.NARRATION in text
    assert "| | V4 | V5 |" in text
    rows = [row for row in text.splitlines() if row.startswith("| ")]
    # Gleiche Einträge trotz verschiedener local_ref: „=“; Handles mit Namen.
    assert any(row.startswith("| = |") and "Maren" in row and "Brotlaib" in row for row in rows)
    assert any(row.startswith("| ◀ |") and "Maren located_in Wirtshaus" in row for row in rows)
    assert any(row.startswith("| ▶ |") and "Brot \\| ist alt." in row and "Wirtshaus" in row for row in rows)
    assert "ne1" not in text and "n7" not in text
    assert s.QUOTE not in "".join(rows)  # Belege bleiben aus der Gegenüberstellung


def test_the_parts_of_a_split_run_are_merged(tmp_path: Path) -> None:
    entities = json.dumps({"new_entities": [{"local_ref": "ne1", "kind": "item", "label": "Brotlaib"}]})
    facts = json.dumps({"added_facts": [{"statement": "Maren hat Hunger.", "lifetime": "momentan"}]})

    _, output = compare(
        tmp_path, [line("a", "V4"), line("b", "V5")],
        [content("a", entities, facts), content("b", entities, facts)],
    )

    text = output.read_text(encoding="utf-8")
    assert "Brotlaib" in text and "Maren hat Hunger." in text and "≠" not in text.split("Zeichen:")[-1]


def test_failed_and_missing_runs_are_named(tmp_path: Path) -> None:
    _, output = compare(
        tmp_path,
        [line("a", "V4", error="invalid_response"), line("b", "V5"), line("c", "V4", repeat=2)],
        [content("a", "kaputt"), content("b", s.brot_answer()), content("c", s.answer())],
    )

    text = output.read_text(encoding="utf-8")
    assert "V4: fehlgeschlagen (invalid_response)" in text
    assert "Wiederholung 2" in text and "V5: nicht gemessen" in text


def test_compare_needs_two_known_variants(tmp_path: Path, capsys) -> None:
    bench = s.write_jsonl(tmp_path / "bench.jsonl", [line("a", "V4")])

    assert main(["compare", "--variants", "V4", "--bench", str(bench)]) == 2
    assert main(["compare", "--variants", "V4,V9", "--bench", str(bench)]) == 2
    assert "V9" in capsys.readouterr().err


def test_compare_without_matching_runs_writes_nothing(tmp_path: Path) -> None:
    code, output = compare(tmp_path, [line("a", "V0")], [content("a", s.answer())])

    assert code == 1 and not output.exists()


def test_the_output_path_can_be_chosen(tmp_path: Path) -> None:
    target = tmp_path / "out" / "c.md"

    code, default = compare(
        tmp_path, [line("a", "V4")], [content("a", s.brot_answer())], "-o", str(target)
    )

    assert code == 0 and target.exists() and not default.exists()


def test_run_report_and_compare_through_the_command_line(tmp_path: Path, monkeypatch, capsys) -> None:
    from tools.extraction_bench.cli import Dependencies

    def answers(client: s.FakeClient, request: Any) -> ChatResponse:
        client.requests.append(request)
        client._recorder.status = 200
        properties = request.response_format.schema["properties"]
        body: dict[str, list[Any]] = {name: [] for name in properties}
        if "added_facts" in body:
            english = "Deine Frage" not in request.messages[0].content
            body["added_facts"] = [{
                "statement": "Maren is hungry and tired of the road." if english else "Maren ist hungrig.",
                "subject_ref": None, "lifetime": "dauerhaft", "evidence": s.QUOTE,
            }]
        return ChatResponse(json.dumps(body, ensure_ascii=False), "stop", "call1")

    monkeypatch.setattr(s.FakeClient, "complete", answers)
    services, _ = s.services(["unbenutzt"])
    dependencies = Dependencies(
        lambda args: s.FakeWorld(),
        lambda args, world: services,
        lambda built: {"provider": "lmstudio", "model": "fake-model", "temperature": 0.3, "max_tokens": 8192},
    )
    logs = s.write_jsonl(tmp_path / "content.jsonl", [s.request_entry()])
    bench = tmp_path / "bench" / "bench.jsonl"

    assert main(
        ["run", "--content", str(logs), "--analysis", str(tmp_path / "none"), "--variants", "V4,V5",
         "--repeat", "2", "--bench", str(bench)], dependencies=dependencies,
    ) == 0
    assert main(["report", "--bench", str(bench)]) == 0
    assert main(["compare", "--variants", "V4,V5", "--bench", str(bench)]) == 0

    out = capsys.readouterr().out
    assert "4 Läufe geschrieben" in out
    assert "Englische Texte: 0 von 2" in out and "Englische Texte: 2 von 2" in out
    text = (bench.parent / "compare-V4-V5.md").read_text(encoding="utf-8")
    assert text.count("Wiederholung") == 2
    assert "Maren ist hungrig." in text and "tired of the road" in text
