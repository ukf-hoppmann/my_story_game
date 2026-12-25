"""V3 (zweistufig mit Register) des Vergleichs-Tools, mit Test-Welt und Modell-Doppel."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tools.extraction_bench.excerpt import trim_excerpt
from tools.extraction_bench.register import build_register, events_text, parse_events
from tools.extraction_bench.report import render
from tools.extraction_bench.variants import prompt_text
from tools.tests import extraction_bench_support as s
from tools.tests.test_extraction_bench_variants import run, select, wide_world

OLD_MAN_TITLE = "Maren nimmt das Brot"


def events_reply(handles: list[str], *, new: bool = True, title: str = OLD_MAN_TITLE) -> str:
    return json.dumps(
        {"events": [{"title": title, "handles": handles, "new": new, "evidence": s.QUOTE}]},
        ensure_ascii=False,
    )


def full_handle(label: str) -> str:
    return next(
        h for h, shape in select(wide_world())[2].entity_shapes.items() if shape.names[0] == label
    )


# --- Register -------------------------------------------------------------------


def test_register_has_one_line_per_entity_with_kind_name_and_aliases_only() -> None:
    projection = select(wide_world())[2]

    register = build_register(projection)

    lines = register.split("\n")
    assert len(lines) == len(projection.entity_handles) == 6
    bertram = next(line for line in lines if "Bertram" in line)
    assert bertram == f"{full_handle('Bertram')} character Bertram | der Wirt"
    assert f"{full_handle('Maren')} character Maren" in lines
    assert f"{full_handle('Silberschwert')} item Silberschwert" in lines
    # keine Beschreibung, Beziehung, Tatsache
    for forbidden in ("Kräuterhexe", "Feuer", "Pilze", "located_in", "possesses"):
        assert forbidden not in register


def test_events_parse_and_render_without_the_evidence_quote() -> None:
    events = parse_events(events_reply(["e1", "e9"]))

    assert [(e.title, e.handles, e.new) for e in events] == [(OLD_MAN_TITLE, ("e1", "e9"), True)]
    text = events_text(events)
    assert text == f"[events]\n1. {OLD_MAN_TITLE} | Handles: e1, e9 | neu: ja"
    assert s.QUOTE not in text
    assert events_text(()) == "[events]\n(keine Ereignisse)"


# --- Nachschlagen ---------------------------------------------------------------


def test_lookup_unites_step_one_handles_name_hits_player_and_scene() -> None:
    state, excerpt, projection = select(wide_world(), "Ilse winkt.")
    ilse, forest = full_handle("Ilse"), full_handle("Schwarzwald")

    trimmed = trim_excerpt(
        excerpt, projection, state.world, "Es wird still im Raum.", (s.MAREN,),
        extra_seeds=[projection.entity_handles[ilse]],
    )

    # Spieler und Ort ohne Namenstreffer, dazu Ilse aus Schritt 1 samt Beziehung (Wald) und Tatsache.
    assert trimmed.name_hits == 0
    assert trimmed.entities == {
        full_handle(n) for n in ("Maren", "Wirtshaus", "Silberschwert", "Bertram", "Ilse", "Schwarzwald")
    }
    assert ilse in trimmed.entities and forest in trimmed.entities
    assert "Kräuterhexe" in trimmed.text and "Ilse sammelt Pilze." in trimmed.text
    assert "[other_names]" not in trimmed.text


def test_lookup_cannot_add_details_the_excerpt_of_the_game_lacks() -> None:
    state, excerpt, projection = select(wide_world())
    ilse = full_handle("Ilse")

    trimmed = trim_excerpt(
        excerpt, projection, state.world, s.NARRATION, (s.MAREN,),
        extra_seeds=[projection.entity_handles[ilse]],
    )

    assert ilse in trimmed.names
    assert "Kräuterhexe" not in trimmed.text


def test_lookup_without_extra_handles_equals_v2() -> None:
    state, excerpt, projection = select(wide_world())

    plain = trim_excerpt(excerpt, projection, state.world, s.NARRATION, (s.MAREN,))
    same = trim_excerpt(excerpt, projection, state.world, s.NARRATION, (s.MAREN,), extra_seeds=())

    assert plain == same


# --- Lauf ----------------------------------------------------------------------


def world():
    return s.FakeWorld({1: s.state(1, wide_world())})


def test_v3_makes_two_calls_and_hands_step_two_the_trimmed_excerpt_and_events(tmp_path: Path) -> None:
    ilse = full_handle("Ilse")
    replies = [s.brot_answer(), events_reply([full_handle("Maren"), ilse, "e99", "l1"]), s.brot_answer()]
    # V0 zuerst, dann Schritt 1, dann Schritt 2 von V3.
    bench, content, written, client = run(tmp_path, replies, "V0,V3", world=world())

    rows = [json.loads(x) for x in bench.read_text(encoding="utf-8").splitlines()]
    assert written == 2 and [r["variant"] for r in rows] == ["V0", "V3"]
    assert len(client.requests) == 3
    step1, step2 = client.requests[1], client.requests[2]
    assert step1.response_format.name == "turn_events"
    assert step1.messages[0].content == prompt_text("v3_schritt1.md")
    assert "[register]\n" in step1.messages[1].content and "Kräuterhexe" not in step1.messages[1].content
    assert step2.response_format.name == "turn_changes"
    assert prompt_text("v3_schritt2.md") in step2.messages[0].content
    world_state = step2.messages[1].content
    # Ilse wurde in Schritt 1 genannt, der Ausschnitt des Spiels hat aber keine Einzelheiten zu ihr.
    assert "Kräuterhexe" not in world_state and f"{ilse} Ilse" in world_state
    assert f"[events]\n1. {OLD_MAN_TITLE} | Handles: {full_handle('Maren')}, {ilse}, e99, l1" in world_state

    v3 = rows[1]
    assert [c["step"] for c in v3["calls"]] == ["events", "extraction"]
    assert v3["duration_s"] == round(sum(c["duration_s"] for c in v3["calls"]), 2)
    assert v3["two_step"] == {
        "events": 1, "new_events": 1, "handles": 4, "unknown_handles": 2, "register_entries": 6
    }
    assert v3["excerpt"]["entities"] == 4 and v3["excerpt"]["name_list"] == 2
    assert v3["result"]["valid"] is True and v3["result"]["approved"] is True
    assert v3["agreement"]["with_v0"]["same"] == 2
    texts = [json.loads(x) for x in content.read_text(encoding="utf-8").splitlines()][1]
    assert [c["step"] for c in texts["calls"]] == ["events", "extraction"]
    assert "[register]" not in json.dumps(texts["calls"][0]["prompt"]["narration"])
    assert texts["calls"][0]["prompt"]["register"].count("\n") == 5
    assert OLD_MAN_TITLE in texts["calls"][0]["answer"]


def test_failing_step_one_fails_the_run_without_falling_back(tmp_path: Path) -> None:
    for first, error in (
        (("{", "length"), "timeout"),  # Limit erreicht
        ("kein json", "invalid_response"),
    ):
        folder = tmp_path / error
        folder.mkdir()
        bench, _, written, client = run(folder, [first], "V3", world=world())
        (row,) = [json.loads(x) for x in bench.read_text(encoding="utf-8").splitlines()]
        assert written == 1 and len(client.requests) == 1  # kein Rückfall, kein zweiter Aufruf
        assert row["result"]["valid"] is False
        assert [c["step"] for c in row["calls"]] == ["events"]
        assert row["result"]["error"] is not None
        assert row["calls"][0]["error_kind"] is not None
        assert row["two_step"]["events"] == 0


def test_failing_step_two_keeps_both_calls(tmp_path: Path) -> None:
    bench, _, _, client = run(tmp_path, [events_reply([full_handle("Maren")]), "kein json"], "V3", world=world())

    (row,) = [json.loads(x) for x in bench.read_text(encoding="utf-8").splitlines()]
    assert len(client.requests) == 2
    assert [c["step"] for c in row["calls"]] == ["events", "extraction"]
    assert row["result"]["valid"] is False and row["two_step"]["events"] == 1


def test_empty_events_still_run_step_two(tmp_path: Path) -> None:
    bench, _, _, client = run(tmp_path, [json.dumps({"events": []}), s.answer()], "V3", world=world())

    (row,) = [json.loads(x) for x in bench.read_text(encoding="utf-8").splitlines()]
    assert len(client.requests) == 2 and row["two_step"]["events"] == 0
    assert "(keine Ereignisse)" in client.requests[1].messages[1].content


# --- Wächter und Report --------------------------------------------------------


def test_the_benchmark_holds_no_event_titles_quotes_or_prompt_text(tmp_path: Path) -> None:
    replies = [events_reply([full_handle("Maren")], title="Geheimer Ereignistitel"), s.brot_answer()]
    bench, content, _, _ = run(tmp_path, replies, "V3", world=world())

    raw = bench.read_text(encoding="utf-8")
    for forbidden in ("Geheimer Ereignistitel", s.QUOTE, "Maren nimmt", "Kräuterhexe", "Ilse",
                      "Zerlege den erzeugten Storytext", "[register]", "[events]"):
        assert forbidden not in raw
    assert "Geheimer Ereignistitel" in content.read_text(encoding="utf-8")


def test_the_report_shows_v3_with_sum_and_steps(tmp_path: Path) -> None:
    replies = [events_reply([full_handle("Maren")]), s.brot_answer()]
    bench, _, _, _ = run(tmp_path, replies, "V3", world=world())

    report = render(bench)

    assert "V3" in report
    assert "Teilschritt events (Ø)" in report and "Teilschritt extraction (Ø)" in report
    assert "Summe je Lauf (Ø): Denken 1400 Token" in report  # 2 × 700
    assert "Schritt 1 (Ø): 1.0 Ereignisse (1.0 neu), 1.0 Handles genannt, 0.0 unbekannt, Register 6.0 Einträge" in report
    markdown = render(bench, "markdown")
    assert "Teilschritt events" in markdown


def test_step_prompts_exist_and_are_german() -> None:
    assert "Register" in prompt_text("v3_schritt1.md") and "[events]" in prompt_text("v3_schritt2.md")
