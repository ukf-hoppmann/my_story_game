from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from story_game.application.llm import (
    CandidateEntity,
    CandidateFact,
    CandidateLifetime,
    CandidateLink,
    CandidateRemoval,
    TurnChangeCandidate,
)
from story_game.application.llm.turn_extraction import CandidateSceneReference
from story_game.domain import (
    EntityKind,
    EntityLink,
    Fact,
    FactLifetime,
    RelationKind,
    StorySequence,
    WorldEntity,
)

from tools.extraction_bench import changes
from tools.extraction_bench.bench import done_keys, prepare_turn, resolve_base, run_bench
from tools.extraction_bench.cli import Dependencies, content_path_for, main
from tools.extraction_bench.report import render
from tools.extraction_bench.turns import load_turns, select_turns
from tools.extraction_bench.variants import REGISTRY, variants_from
from tools.extraction_bench.world import CommittedTurn
from tools.tests import extraction_bench_support as s

INPUT_TAIL = "0000-0000-0000-000000000000"


# --- Laden ------------------------------------------------------------------


def test_turns_come_from_content_file_with_base_revision_from_analysis(tmp_path: Path) -> None:
    content = s.write_jsonl(
        tmp_path / "story-game.content.jsonl",
        [s.request_entry(content_id="b" * 32, moment="2026-12-18T11:00:00+00:00"),
         {"event": "openai_compatible.request", "content_id": "x"}],
    )
    s.write_jsonl(
        tmp_path / "story-game.content.jsonl.1",
        [s.request_entry(content_id="a" * 32, input_id="33333333-3333-3333-3333-333333333333")],
    )
    analysis = s.write_jsonl(
        tmp_path / "story-game.debug.jsonl",
        [
            {"event": "extract_story_turn_changes.request", "content": "b" * 32, "base_revision": 7},
            {"event": "play_story_turn.start", "content": "a" * 32, "base_revision": 99},
        ],
    )

    turns = load_turns(content, analysis)

    assert [turn.content_id for turn in turns] == ["a" * 32, "b" * 32]  # rotierte Datei zuerst
    assert turns[0].base_revision is None  # älterer Zug ohne Feld
    assert turns[1].base_revision == 7
    assert turns[1].narration == s.NARRATION
    assert turns[1].run_id == s.RUN


def test_broken_lines_and_missing_analysis_file_do_not_stop_loading(tmp_path: Path) -> None:
    content = tmp_path / "c.jsonl"
    content.write_text(
        "kein json\n" + json.dumps(s.request_entry()) + "\n" + json.dumps({"event": "x"}) + "\n",
        encoding="utf-8",
    )

    turns = load_turns(content, tmp_path / "gibt-es-nicht.jsonl")

    assert len(turns) == 1 and turns[0].base_revision is None


def test_select_turns_takes_the_last_ones_and_filters_by_id_prefix() -> None:
    first = s.stored_turn(content_id="a" * 32, input_id="aaaa" + INPUT_TAIL)
    second = s.stored_turn(content_id="b" * 32, input_id="bbbb" + INPUT_TAIL)

    assert select_turns([first, second], last=1) == [second]
    assert select_turns([first, second], input_id="aaaa") == [first]
    assert select_turns([first, second], run_id="zzz") == []
    assert select_turns([first, second], first=1) == [first]
    assert select_turns([first, second], content_id=second.content_id[:6]) == [second]


def test_base_revision_from_the_log_is_exact_and_otherwise_estimated_by_time() -> None:
    world = s.FakeWorld(revision_before=4)

    assert resolve_base(s.stored_turn(base_revision=2), world) == (2, False)
    assert resolve_base(s.stored_turn(base_revision=None), world) == (4, True)
    assert resolve_base(s.stored_turn(base_revision=None), s.FakeWorld(revision_before=None)) is None


def after_world(before=None):
    before = before or s.world()
    return type(before)(
        entities=(*before.entities, WorldEntity(s.sid("brot"), EntityKind.ITEM, "Brotlaib")),
        links=(*before.links, EntityLink(s.sid("l-brot"), s.MAREN, s.sid("brot"), RelationKind.POSSESSES)),
        facts=before.facts,
        scene_location_ids=before.scene_location_ids,
    )


def committed_world() -> s.FakeWorld:
    return s.FakeWorld(
        {1: s.state(1), 2: s.state(2, after_world())}, committed=CommittedTurn(1, 2)
    )


def test_prepare_turn_rebuilds_the_projection_of_the_game_and_the_reference() -> None:
    prepared = prepare_turn(s.stored_turn(), committed_world(), summary_segments=2)

    assert prepared.base_revision == 1 and not prepared.estimated
    assert prepared.world_matches_log  # nachgebauter Ausschnitt == Text im Log
    assert prepared.reference == (
        ("new_entities", "item", (), True),
        ("added_links", "possesses", ("e1", "+item"), True),
    )
    assert {"e1", "l1", "f1"} <= prepared.full_handles


def test_prepare_turn_flags_a_world_that_differs_from_the_log() -> None:
    turn = replace(s.stored_turn(), logged_world="anderer Weltausschnitt")

    prepared = prepare_turn(turn, s.FakeWorld(), summary_segments=2)

    assert not prepared.world_matches_log
    assert prepared.reference is None  # Zug nicht festgeschrieben
    assert "nicht festgeschrieben" in prepared.reference_note


def test_prepare_turn_names_a_different_base_as_reason_for_no_reference() -> None:
    world = s.FakeWorld({1: s.state(1), 2: s.state(2, after_world())}, committed=CommittedTurn(2, 3))

    prepared = prepare_turn(s.stored_turn(), world, summary_segments=2)

    assert prepared.reference is None
    assert prepared.reference_note == "keine Spiel-Referenz: Spiel schrieb auf Revision 2 fest"


def test_prepare_turn_with_reference_has_no_note() -> None:
    assert prepare_turn(s.stored_turn(), committed_world(), summary_segments=2).reference_note == ""


# --- Tupel und Vergleich ------------------------------------------------------


def candidate() -> TurnChangeCandidate:
    maren = s.handle("Maren")
    return TurnChangeCandidate(
        new_entities=(CandidateEntity("ne1", EntityKind.ITEM, "Brotlaib", "", (), (), None),),
        added_links=(CandidateLink(maren, "ne1", RelationKind.POSSESSES, None, "", None),),
        added_facts=(CandidateFact("Es ist Brot.", "ne1", None),),
        scene=(CandidateSceneReference(s.handle("Wirtshaus"), None),),
    )


def test_candidate_tuples_are_text_free_and_use_handles_and_new_markers() -> None:
    tuples = changes.candidate_tuples(candidate(), s.projection(), s.world())

    assert tuples == (
        ("new_entities", "item", (), True),
        ("added_links", "possesses", ("e1", "+item"), True),
        ("added_facts", "fact", ("+item",), True),
    )  # die wiederholte Szene ist keine Änderung


def test_a_scene_move_is_a_change() -> None:
    moved = TurnChangeCandidate(scene=(CandidateSceneReference(s.handle("Schwarzwald"), None),))

    assert changes.candidate_tuples(moved, s.projection(), s.world()) == (
        ("scene", "set", (s.handle("Schwarzwald"),), False),
    )


def test_reference_tuples_come_from_the_difference_of_two_worlds() -> None:
    before = s.world()
    after = type(before)(
        entities=tuple(
            e if e.id != s.WIRT else WorldEntity(
                e.id, e.kind, e.label, "wütend", e.actor, e.conditions, e.aliases
            )
            for e in before.entities
        ),
        links=tuple(link for link in before.links if link.id != s.sid("l-sword")),
        facts=(),
        scene_location_ids=(s.FOREST,),
    )

    assert changes.reference_tuples(before, after, s.projection()) == (
        ("entity_updates", "update", (s.handle("Bertram"),), False),
        ("removed_links", "remove", (s.link_handle(s.MAREN, s.SWORD),), False),
        ("removed_facts", "remove", ("f1",), False),
        ("scene", "set", (s.handle("Schwarzwald"),), False),
    )


def test_new_facts_are_told_apart_by_their_lifetime() -> None:
    proposed = TurnChangeCandidate(
        added_facts=tuple(
            CandidateFact("Text.", None, None, lifetime)
            for lifetime in (
                CandidateLifetime.PERMANENT,
                CandidateLifetime.SCENE,
                CandidateLifetime.MOMENTARY,
            )
        )
    )

    assert [kind for _, kind, _, _ in changes.candidate_tuples(proposed, s.projection(), s.world())] == [
        "fact",
        "fact_scene",
        "fact_momentary",
    ]


def test_reference_tuples_take_the_kind_of_a_new_fact_from_its_lifetime() -> None:
    before = s.world()
    after = replace(
        before,
        facts=(
            *before.facts,
            Fact(s.sid("f-neu"), "Bleibt."),
            Fact(s.sid("f-szene"), "Verriegelt.", lifetime=FactLifetime.SCENE),
        ),
    )

    assert changes.reference_tuples(before, after, s.projection()) == (
        ("added_facts", "fact", ("",), False),
        ("added_facts", "fact_scene", ("",), False),
    )


def test_an_expired_scene_fact_is_not_a_removal_of_the_model() -> None:
    before = s.world()
    after = replace(
        before,
        facts=tuple(replace(fact, inactive_at=StorySequence(2)) for fact in before.facts),
    )

    assert changes.reference_tuples(before, after, s.projection()) == ()


def test_a_deactivated_item_is_its_own_change_in_candidate_and_reference() -> None:
    sword = s.handle("Silberschwert")
    proposed = TurnChangeCandidate(deactivated_entities=(CandidateRemoval(sword, None),))
    assert changes.candidate_tuples(proposed, s.projection(), s.world()) == (
        ("deactivated_entities", "remove", (sword,), False),
    )

    before = s.world()
    after = type(before)(
        entities=tuple(
            replace(e, inactive_at=StorySequence(2)) if e.id == s.SWORD else e
            for e in before.entities
        ),
        links=before.links,
        facts=before.facts,
        scene_location_ids=before.scene_location_ids,
    )
    assert changes.reference_tuples(before, after, s.projection()) == (
        ("deactivated_entities", "remove", (sword,), False),
    )


def test_compare_counts_equal_only_variant_and_only_reference_as_multisets() -> None:
    a = ("added_facts", "fact", ("e1",), False)
    b = ("removed_facts", "remove", ("f1",), False)
    c = ("new_entities", "item", (), True)

    result = changes.compare((a, a, c), (a, b))

    assert result == changes.Agreement(same=1, only_variant=2, only_reference=1)


def test_outside_excerpt_counts_reference_items_with_unseen_or_outside_handles() -> None:
    reference = (
        ("added_facts", "fact", ("e1",), False),
        ("added_facts", "fact", ("e2",), False),
        ("removed_links", "remove", ("xabc123",), False),
        ("new_entities", "item", (), True),
    )

    assert changes.outside_excerpt(reference, frozenset({"e1"})) == 2


def test_tuples_survive_a_json_round_trip() -> None:
    original = (("added_links", "possesses", ("e1", "+item"), True),)

    assert changes.from_json(changes.to_json(original)) == original


# --- Lauf mit Modell-Doppel ---------------------------------------------------


def run_once(
    tmp_path: Path,
    replies: list[Any],
    *,
    variants: str = "V0",
    repeat: int = 1,
    limit: int | None = None,
    world: s.FakeWorld | None = None,
    turns: list[Any] | None = None,
) -> tuple[Path, Path, int, s.FakeClient]:
    bench = tmp_path / "bench" / "bench.jsonl"
    services, client = s.services(replies, limit or 8192)
    with open(tmp_path / "out.txt", "w", encoding="utf-8") as out:
        written = run_bench(
            turns or [s.stored_turn()],
            variants_from(variants),
            repeat=repeat,
            limit=limit,
            world=world or s.FakeWorld(),
            services_for=lambda: services,
            generation_of=lambda: {
                "provider": "lmstudio", "model": "fake-model",
                "temperature": 0.3, "max_tokens": limit or 8192,
            },
            bench_path=bench,
            content_path=content_path_for(bench),
            summary_segments=2,
            out=out,
        )
    return bench, content_path_for(bench), written, client


def lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_v0_is_built_like_the_game_and_measured(tmp_path: Path) -> None:
    bench, _, written, client = run_once(tmp_path, [s.brot_answer()], world=committed_world())

    assert written == 1
    (line,) = lines(bench)
    request = client.requests[0]
    assert request.model == "fake-model" and request.temperature == 0.3 and request.max_tokens == 8192
    assert s.NARRATION in request.messages[1].content
    assert s.projection().text in request.messages[1].content  # gleicher Ausschnitt wie im Spiel
    assert line["variant"] == "V0" and line["repeat"] == 1 and line["limit_override"] is None
    assert line["turn"] == {
        "narration_chars": len(s.NARRATION), "base_revision": 1, "base_revision_estimated": False,
        "world_matches_log": True, "game_reference": True,
    }
    assert line["excerpt"] == {
        "entities": 5, "links": 3, "facts": 1, "truncated": False, "name_hits": 2, "name_list": 0
    }  # Maren und „der Wirt“ stehen in der Erzählung
    (call,) = line["calls"]
    assert call["prompt_tokens"] == 1800 and call["completion_tokens"] == 900
    assert call["reasoning_tokens"] == 700 and call["finish_reason"] == "stop"
    assert call["reasoning"]["handles"]["distinct"] == 1  # Messung wie llm.reasoning_shape
    result = line["result"]
    assert result["valid"] and result["approved"] is True and result["rejection"] is None
    assert result["changes_by_area"]["new_entities"] == 1 and result["changes_by_area"]["added_links"] == 1
    assert result["evidence"] == {"items": 2, "with_evidence": 2, "found": 2}
    assert line["agreement"]["with_game"] == {"same": 2, "only_variant": 0, "only_reference": 0}
    assert line["agreement"]["with_v0"] is None


def test_a_run_cut_off_at_the_limit_is_a_failed_result_with_its_numbers(tmp_path: Path) -> None:
    bench, _, _, _ = run_once(tmp_path, [("", "length")], limit=8192)

    (line,) = lines(bench)
    assert line["result"]["valid"] is False and line["result"]["approved"] is None
    assert line["result"]["error"] == "model_failure"
    (call,) = line["calls"]
    assert call["error_kind"] == "incomplete" and call["reasoning_tokens"] == 700
    assert line["limit_override"] == 8192


def test_a_proposal_with_a_refused_item_is_partially_approved_with_the_dropped_code(
    tmp_path: Path,
) -> None:
    # Eine Szene muss ein Ort sein, keine Figur: der Eintrag fällt weg, der Zug bleibt.
    refused = s.answer(scene=[{"reference": s.handle("Maren"), "evidence": s.QUOTE}])

    bench, _, _, _ = run_once(tmp_path, [refused])

    (line,) = lines(bench)
    assert line["result"]["valid"] is True and line["result"]["approved"] is True
    assert line["result"]["rejection"] is None
    assert line["result"]["dropped"] == 1
    assert line["result"]["dropped_codes"] == {"scene_not_location": 1}


def test_an_unknown_handle_is_dropped_by_the_game_and_still_approved(tmp_path: Path) -> None:
    dropped = s.answer(
        entity_updates=[{"handle": "e99", "description": "x", "conditions": None, "aliases": None, "evidence": s.QUOTE}]
    )

    bench, _, _, _ = run_once(tmp_path, [dropped])

    (line,) = lines(bench)
    assert line["result"]["approved"] is True  # Regel 4 von story-turn: einzeln verworfen


def test_repeat_and_skipping_finished_runs(tmp_path: Path) -> None:
    bench, _, written, client = run_once(tmp_path, [s.brot_answer()], repeat=2)
    assert written == 2 and len(client.requests) == 2
    assert {key[2] for key in done_keys(bench)} == {1, 2}

    services, client = s.services([s.brot_answer()])
    with open(tmp_path / "o2.txt", "w", encoding="utf-8") as out:
        again = run_bench(
            [s.stored_turn()], variants_from("V0"), repeat=3, limit=None, world=s.FakeWorld(),
            services_for=lambda: services, generation_of=lambda: {},
            bench_path=bench, content_path=content_path_for(bench), summary_segments=2, out=out,
        )

    assert again == 1 and len(client.requests) == 1  # nur Wiederholung 3 fehlte
    assert len(lines(bench)) == 3


def test_another_limit_is_a_separate_measurement(tmp_path: Path) -> None:
    bench, _, _, _ = run_once(tmp_path, [s.brot_answer()])
    _, _, written, _ = run_once(tmp_path, [s.brot_answer()], limit=4096)

    assert written == 1 and len(lines(bench)) == 2


def test_a_turn_without_basis_is_skipped_with_a_message_and_nothing_is_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bench, _, written, _ = run_once(
        tmp_path, [s.brot_answer()], world=s.FakeWorld(revision_before=None),
        turns=[s.stored_turn(base_revision=None)],
    )

    assert written == 0 and not bench.exists()
    assert "nicht ladbar" in capsys.readouterr().err


def test_unknown_variants_are_refused_with_the_known_ones() -> None:
    with pytest.raises(ValueError, match="V0"):
        variants_from("V0,V9")
    assert set(REGISTRY) == {"V0", "V1", "V2", "V3", "V4"}


# --- Wächter: keine Texte in bench.jsonl -----------------------------------------


SAFE_STRING = re.compile(r"[A-Za-z0-9_.:+@/\- ]{0,64}")


def strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [item for key, child in value.items() for item in (*strings(key), *strings(child))]
    if isinstance(value, list):
        return [item for child in value for item in strings(child)]
    return []


def test_the_benchmark_file_holds_no_text_but_the_content_file_does(tmp_path: Path) -> None:
    refused = s.answer(
        entity_updates=[{"handle": "e99", "description": "geheim", "conditions": None, "aliases": None, "evidence": s.QUOTE}]
    )
    bench, content, _, _ = run_once(tmp_path, [s.brot_answer(), refused], repeat=2)

    raw = bench.read_text(encoding="utf-8")
    for forbidden in ("Maren nimmt", "Brotlaib", "Bertram", "Wirtshaus", "Silberschwert",
                      "geheim", "Ich prüfe", "worldstate", s.QUOTE, "Brot"):
        assert forbidden not in raw
    for line in lines(bench):
        for text in strings(line):
            assert SAFE_STRING.fullmatch(text), f"Text in bench.jsonl: {text[:40]!r}"
    # Inhalte liegen getrennt, verknüpft über bench_id.
    bench_ids = {line["bench_id"] for line in lines(bench)}
    texts = lines(content)
    assert {entry["bench_id"] for entry in texts} == bench_ids
    first = texts[0]["calls"][0]
    assert s.NARRATION in first["prompt"]["narration"] and "e1" in first["prompt"]["world_state"]
    assert first["prompt"]["system_prompts"] and "Brotlaib" in first["answer"]
    assert first["reasoning"].startswith("Ich prüfe")


def test_variants_after_v0_compare_with_v0_of_the_same_repeat(tmp_path: Path) -> None:
    class Echo:
        """Variante V9: liefert genau das Ergebnis von V0 (nur für diesen Test)."""

        id = "V9"
        description = "test"

        def run(self, turn: Any, services: Any) -> Any:
            return REGISTRY["V0"].run(turn, services)

    REGISTRY["V9"] = Echo()  # type: ignore[assignment]
    try:
        bench, _, _, _ = run_once(tmp_path, [s.brot_answer()], variants="V9,V0")
    finally:
        del REGISTRY["V9"]

    rows = lines(bench)
    assert [row["variant"] for row in rows] == ["V0", "V9"]  # V0 immer zuerst
    assert rows[1]["agreement"]["with_v0"] == {"same": 2, "only_variant": 0, "only_reference": 0}


# --- Report ---------------------------------------------------------------------


def sample(variant: str, repeat: int, thinking: int, seconds: float, valid: bool = True, **extra: Any) -> dict[str, Any]:
    return {
        "event": "bench.run", "timestamp": f"2026-12-18T10:0{repeat}:00+00:00", "bench_id": f"{variant}{repeat}",
        "run_id": s.RUN, "input_id": s.INPUT, "source_content_id": s.CONTENT,
        "variant": variant, "repeat": repeat, "limit_override": extra.pop("limit", None),
        "turn": {"narration_chars": 900, "base_revision": 5, "base_revision_estimated": True,
                 "world_matches_log": True, "game_reference": True},
        "calls": [{"step": "extraction", "reasoning_tokens": thinking}],
        "duration_s": seconds,
        "result": {
            "valid": valid, "error": None if valid else "model_failure",
            "changes_by_area": {a: (1 if a == "added_facts" else 0) for a in changes.AREAS} if valid else None,
            "evidence": {"items": 2, "with_evidence": 2, "found": 1},
            "approved": True if valid else None, "rejection": None,
        },
        "agreement": {
            "with_v0": {"same": 1, "only_variant": 1, "only_reference": 0} if variant != "V0" else None,
            "with_game": {"same": 1, "only_variant": 0, "only_reference": 2},
            "reference_outside_excerpt": 1 if variant != "V0" else 0,
        },
        "changes": [],
    }


def test_report_per_variant_and_per_turn_as_text(tmp_path: Path) -> None:
    path = s.write_jsonl(
        tmp_path / "bench.jsonl",
        [sample("V0", 1, 12000, 600.0), sample("V0", 2, 8000, 400.0),
         sample("V0", 1, 6000, 300.0, valid=False, limit=8192), sample("V1", 1, 3000, 120.0)],
    )

    text = render(path)

    assert "4 Läufe" in text
    assert re.search(r"V0\s+2\s+100 %\s+10000 \(8000–12000\)\s+500 \(400–600\)", text)
    assert re.search(r"V0 @8192\s+1\s+0 %", text)  # Erfolgsquote bei 8192 getrennt
    assert "V1" in text and "1 gleich / 1 nur Variante / 0 nur Referenz" in text
    assert "1 gleich / 0 nur Variante / 2 nur Referenz" in text  # mit Spiel
    assert "added_facts 1.0" in text
    assert "außerhalb des Ausschnitts (Summe): 1" in text
    assert "11111111/22222222" in text and "5*" in text  # je Zug eine Zeile je Variante
    assert "Basisrevision geschätzt" in text


def test_report_shows_partially_approved_turns_with_dropped_codes(tmp_path: Path) -> None:
    first, second = sample("V0", 1, 1000, 10.0), sample("V0", 2, 1000, 10.0)
    first["result"].update(dropped=2, dropped_codes={"scene_not_location": 1, "located_in_duplicate": 1})
    second["result"].update(dropped=0, dropped_codes={})
    path = s.write_jsonl(tmp_path / "bench.jsonl", [first, second])

    text = render(path)

    assert "Teilweise freigegeben: 1 von 2 Zügen" in text
    assert "verworfene Einträge: 2 (" in text and "scene_not_location ×1" in text


def test_report_as_markdown_and_empty_file(tmp_path: Path) -> None:
    path = s.write_jsonl(tmp_path / "bench.jsonl", [sample("V0", 1, 1000, 60.0)])

    markdown = render(path, "markdown")

    assert markdown.startswith("# Extraktions-Vergleich")
    assert "| Variante | Läufe | Erfolg |" in markdown and "|---|" in markdown
    assert "Keine Benchmarks" in render(tmp_path / "leer.jsonl")


# --- Befehle -----------------------------------------------------------------


def test_cli_list_run_and_report_work_together(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    content = s.write_jsonl(tmp_path / "c.jsonl", [s.request_entry()])
    analysis = s.write_jsonl(
        tmp_path / "a.jsonl",
        [{"event": "extract_story_turn_changes.request", "content": s.CONTENT, "base_revision": 1}],
    )
    bench = tmp_path / "b" / "bench.jsonl"

    assert main(["list", "--content", str(content), "--analysis", str(analysis)]) == 0
    listing = capsys.readouterr().out
    assert "11111111" in listing and "22222222" in listing and "1 Züge" in listing

    services, _ = s.services([s.brot_answer()])
    dependencies = Dependencies(
        world=lambda args: s.FakeWorld(),
        services=lambda args, world: services,
        generation=lambda services: {"provider": "lmstudio", "model": "fake-model"},
        summary_segments=lambda args: 2,
    )
    code = main(
        ["run", "--content", str(content), "--analysis", str(analysis), "--bench", str(bench),
         "--variants", "V0", "--repeat", "2", "--last", "5"],
        dependencies=dependencies,
    )
    assert code == 0 and len(lines(bench)) == 2 and content_path_for(bench).exists()
    assert "2 Läufe geschrieben" in capsys.readouterr().out

    assert main(["report", "--bench", str(bench), "--format", "markdown", "-o", str(tmp_path / "r.md")]) == 0
    assert (tmp_path / "r.md").read_text(encoding="utf-8").startswith("# Extraktions-Vergleich")


def test_cli_rejects_bad_options_before_touching_anything(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    content = s.write_jsonl(tmp_path / "c.jsonl", [s.request_entry()])
    never = Dependencies(
        world=lambda args: pytest.fail("keine DB bei falschen Optionen"),
        services=lambda args, world: pytest.fail("kein Modell"),
        generation=lambda services: {},
        summary_segments=lambda args: 2,
    )

    assert main(["run", "--content", str(content), "--variants", "V7"], dependencies=never) == 2
    assert main(["run", "--content", str(content), "--repeat", "0"], dependencies=never) == 2
    assert main(["run", "--content", str(content), "--timeout", "0"], dependencies=never) == 2
    assert "Unbekannte Variante" in capsys.readouterr().err


def test_postgres_world_source_turns_logged_text_ids_into_stable_ids() -> None:
    """Log-IDs sind Text; die Spiel-Speicher erwarten echte UUIDs (Fehler aus dem ersten echten Lauf)."""

    pytest.importorskip("psycopg")
    from types import SimpleNamespace
    from uuid import UUID

    from story_game.domain import StableId
    from tools.extraction_bench.world import PostgresWorldSource

    run_id, input_id = "71c6af0b-93cd-461f-8a20-edf86fce752c", "0b7f9a1c-2d3e-4f50-8a61-7b8c9d0e1f23"
    seen: list[object] = []

    class Recorder:
        def load_state(self, run: object, revision: object) -> str:
            seen.append(run)
            return "state"

        def load_run(self, run: object) -> None:
            seen.append(run)
            raise LookupError

        def get(self, run: object, input_: object) -> object:
            seen.extend((run, input_))
            return SimpleNamespace(text="t", issuer="i", subject="s")

    source = PostgresWorldSource("postgresql://unused@localhost:1/none")
    source._store = Recorder()  # type: ignore[assignment]
    source._inputs = Recorder()  # type: ignore[assignment]

    assert source.load_state(run_id, 3) == "state"
    source.load_input(run_id, input_id)
    with pytest.raises(LookupError):
        source.controlled_ids(run_id, "issuer", "subject")

    assert seen == [
        StableId(UUID(run_id)), StableId(UUID(run_id)), StableId(UUID(input_id)), StableId(UUID(run_id))
    ]


def test_timeout_option_replaces_the_wait_from_llm_toml_only_when_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tools.extraction_bench import model
    from tools.extraction_bench.cli import DEFAULT_LLM_CONFIG

    factories: dict[str, object] = {}

    class Capture:
        def __init__(self, factory: object, http_client: object) -> None:
            factories[getattr(factory, "__name__", "")] = factory

    monkeypatch.setattr(model, "OpenAiCompatibleClient", Capture)

    model.build_runner(DEFAULT_LLM_CONFIG, timeout_seconds=1800)
    assert factories["lmstudio"]().timeout_seconds == 1800  # type: ignore[operator]

    model.build_runner(DEFAULT_LLM_CONFIG)
    configured = model.TomlLlmConfigurationLoader().load(DEFAULT_LLM_CONFIG).provider("lmstudio")
    assert factories["lmstudio"]().timeout_seconds == configured.timeout_seconds  # type: ignore[operator]
