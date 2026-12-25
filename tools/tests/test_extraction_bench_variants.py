"""V1 (umgedreht) und V2 (zugeschnitten) des Vergleichs-Tools, mit Test-Welt und Modell-Doppel."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from story_game.application.contracts import Success
from story_game.application.select_extraction_excerpt import (
    SelectExtractionExcerptRequest,
    build_extraction_excerpt_selection,
)
from story_game.application.story_prompt_sections import extraction_projection
from story_game.domain import ActorProfile, ActorRole, EntityKind, EntityLink, Fact, RelationKind, WorldEntity
from story_game.infrastructure.llm.openai_compatible.models import ChatResponse

from tools.extraction_bench import changes
from tools.extraction_bench.cli import content_path_for
from tools.extraction_bench.excerpt import trim_excerpt
from tools.extraction_bench.report import render
from tools.extraction_bench.variants import REGISTRY, prompt_text
from tools.tests import extraction_bench_support as s

ILSE = s.sid("ilse")


def wide_world():
    """Test-Welt: dazu eine ferne Figur im Wald mit eigener Beziehung und Tatsache."""

    base = s.world()
    return replace(
        base,
        entities=(
            *base.entities,
            WorldEntity(ILSE, EntityKind.CHARACTER, "Ilse", description="Kräuterhexe",
                        actor=ActorProfile(ActorRole.NEUTRAL)),
        ),
        links=(*base.links, EntityLink(s.sid("l-ilse"), ILSE, s.FOREST, RelationKind.LOCATED_IN)),
        facts=(*base.facts, Fact(s.sid("f-ilse"), "Ilse sammelt Pilze.", subject_id=ILSE)),
    )


def select(world_state, narration: str = s.NARRATION):
    state = s.state(1, world_state)
    selected = build_extraction_excerpt_selection().apply(
        SelectExtractionExcerptRequest(world_state, (s.MAREN,), narration)
    )
    assert isinstance(selected, Success)
    return state, selected.data, extraction_projection(selected.data)


def handles_of(text: str) -> dict[str, str]:
    """Handle → Rest der Zeile, je Abschnitt eindeutig (Handles sind überall verschieden)."""

    found = {}
    without_register = "\n\n".join(
        block for block in text.split("\n\n") if not block.startswith("[register]")
    )
    for line in without_register.split("\n"):
        head, _, rest = line.partition(" ")
        if head[:1] in "elf" and head[1:].isdigit():
            found.setdefault(head, line)
    return found


def test_trim_keeps_player_scene_named_and_their_direct_neighbours_in_full() -> None:
    state, context, projection = select(wide_world())
    full = {label: h for h, shape in projection.entity_shapes.items() for label in shape.names[:1]}

    trimmed = trim_excerpt(context, projection, state.world, s.NARRATION, (s.MAREN,))

    # Maren (Spieler), Wirtshaus (Ort, genannt), Bertram (über „den Wirt“ genannt),
    # Silberschwert (Beziehung von Maren, anderes Ende) sind voll.
    assert trimmed.entities == {full[n] for n in ("Maren", "Bertram", "Wirtshaus", "Silberschwert")}
    # Schwarzwald und Ilse stehen nur in der Namensliste, ohne Beschreibung.
    assert trimmed.names == {full["Schwarzwald"], full["Ilse"]}
    assert trimmed.name_hits == 3  # Maren, Bertram, Wirtshaus
    assert "Kräuterhexe" not in trimmed.text and "Ilse sammelt" not in trimmed.text
    assert f"[other_names]\n{full['Schwarzwald']} Schwarzwald\n{full['Ilse']} Ilse" in trimmed.text
    # Der Ausschnitt des Spiels enthält Ilses Beziehung und Tatsache schon nicht.
    assert len(trimmed.links) == 3 and len(projection.link_handles) == 3
    assert len(trimmed.facts) == 1 and len(projection.fact_handles) == 1
    assert "[register]" not in trimmed.text


def test_trim_keeps_the_handles_and_lines_of_the_full_projection() -> None:
    state, context, projection = select(wide_world())

    trimmed = trim_excerpt(context, projection, state.world, s.NARRATION, (s.MAREN,))

    original, kept = handles_of(projection.text), handles_of(trimmed.text)
    for handle in trimmed.visible:
        assert kept[handle] == original[handle]  # unveränderte Zeile, gleiche Nummer
    assert set(kept) == trimmed.visible | trimmed.names
    assert trimmed.names == set(projection.entity_handles) - trimmed.entities


def test_trim_without_a_name_hit_keeps_only_player_scene_and_their_links() -> None:
    state, context, projection = select(wide_world())

    trimmed = trim_excerpt(context, projection, state.world, "Es wird still im Raum.", (s.MAREN,))

    assert trimmed.name_hits == 0
    assert "Ilse" in trimmed.text and "Kräuterhexe" not in trimmed.text
    assert {"Maren", "Wirtshaus"} <= {projection.entity_shapes[h].names[0] for h in trimmed.entities}


def test_reference_changes_to_listed_names_count_as_outside_the_excerpt() -> None:
    state, context, projection = select(wide_world())
    trimmed = trim_excerpt(context, projection, state.world, s.NARRATION, (s.MAREN,))
    forest = next(h for h, shape in projection.entity_shapes.items() if shape.names[0] == "Schwarzwald")
    maren = next(h for h, shape in projection.entity_shapes.items() if shape.names[0] == "Maren")
    reference = (("added_links", "located_in", (maren, forest), False),
                 ("added_links", "possesses", (maren, "+item"), True))

    assert changes.outside_excerpt(reference, trimmed.visible) == 1
    assert changes.outside_excerpt(reference, frozenset(projection.entity_handles)) == 0


def run(tmp_path: Path, replies: list[Any], variants: str, world: s.FakeWorld | None = None):
    from tools.tests.test_extraction_bench import run_once

    return run_once(tmp_path, replies, variants=variants, world=world)


def committed_with(world_state) -> s.FakeWorld:
    from tools.extraction_bench.world import CommittedTurn
    from tools.tests.test_extraction_bench import after_world

    return s.FakeWorld(
        {1: s.state(1, world_state), 2: s.state(2, after_world(world_state))}, committed=CommittedTurn(1, 2)
    )


def test_v0_v1_v2_run_together_and_v1_v2_compare_with_v0(tmp_path: Path) -> None:
    bench, _, written, client = run(tmp_path, [s.brot_answer()], "V0,V1,V2", world=s.FakeWorld(
        {1: s.state(1, wide_world())}))

    rows = [json.loads(x) for x in bench.read_text(encoding="utf-8").splitlines()]
    assert written == 3 and [r["variant"] for r in rows] == ["V0", "V1", "V2"]
    by_variant = {r["variant"]: r for r in rows}
    v0, v1, v2 = (client.requests[i] for i in range(3))
    # V1: gleicher Ausschnitt wie V0, anderer Prompt (Option des Pakets bleibt).
    assert v1.messages[1].content == v0.messages[1].content
    assert v1.messages[0].content != v0.messages[0].content
    assert "Gehe den Weltausschnitt nicht Zeile für Zeile durch" in v1.messages[0].content
    assert "Prüfe alle relevanten WorldState-Bereiche" in v1.messages[0].content
    assert v1.response_format == v0.response_format  # gleiches Antwortschema turn_changes
    # V2: zugeschnitten, mit Namensliste und dem Zusatzsatz im Prompt.
    assert "[other_names]" in v2.messages[1].content and "[other_names]" not in v1.messages[1].content
    assert len(v2.messages[1].content) < len(v1.messages[1].content)
    assert prompt_text("v2_zusatz.md") in v2.messages[0].content
    # V1 sieht wie V0: Schwarzwald und Ilse nur als Registerzeile.
    assert by_variant["V1"]["excerpt"]["name_list"] == 2
    assert "[register]" in v1.messages[1].content and "[register]" not in v2.messages[1].content
    assert by_variant["V2"]["excerpt"] == {
        "entities": 4, "links": 3, "facts": 1, "truncated": False, "name_hits": 3, "name_list": 2
    }
    for name in ("V1", "V2"):
        assert by_variant[name]["result"]["approved"] is True
        assert by_variant[name]["result"]["evidence"] == {"items": 2, "with_evidence": 2, "found": 2}
    assert by_variant["V1"]["agreement"]["with_v0"]["same"] == 2
    assert by_variant["V2"]["agreement"]["with_v0"]["same"] == 2


def test_v2_reports_reference_changes_outside_its_excerpt(tmp_path: Path) -> None:
    # Spiel: Maren nimmt Brot (voll sichtbar). V2 sieht alles dafür, V1 ebenso: 0.
    bench, _, _, _ = run(tmp_path, [s.brot_answer()], "V0,V2", world=committed_with(wide_world()))
    rows = {json.loads(x)["variant"]: json.loads(x) for x in bench.read_text(encoding="utf-8").splitlines()}
    assert rows["V2"]["agreement"]["reference_outside_excerpt"] == 0
    assert rows["V2"]["agreement"]["with_game"] == {"same": 2, "only_variant": 0, "only_reference": 0}
    assert "außerhalb des Ausschnitts (Summe): 0" in render(bench)


def test_the_benchmark_of_v1_and_v2_holds_no_text_and_the_report_shows_them(tmp_path: Path) -> None:
    bench, content, _, _ = run(tmp_path, [s.brot_answer()], "V0,V1,V2",
                               world=s.FakeWorld({1: s.state(1, wide_world())}))

    raw = bench.read_text(encoding="utf-8")
    for forbidden in ("Ilse", "Kräuterhexe", "Schwarzwald", "other_names", "Gehe den Weltausschnitt",
                      "Maren nimmt", s.QUOTE):
        assert forbidden not in raw
    texts = [json.loads(x) for x in content.read_text(encoding="utf-8").splitlines()]
    v2_world = texts[2]["calls"][0]["prompt"]["world_state"]
    assert "[other_names]" in v2_world and "Ilse" in v2_world

    report = render(bench)
    assert "V1" in report and "V2" in report
    assert "2.0 nur Namensliste" in report and "Ausschnitt (Mittel): 4.0 Entitäten voll" in report


def test_prompts_keep_the_content_rules_of_the_game_prompt() -> None:
    """V1/V2 ändern nur die Vorgehensweise: die inhaltlichen Regeln stehen unverändert im Text."""

    import tomllib

    package = tomllib.loads((s.PROMPTS / "story.base" / "1.toml").read_text(encoding="utf-8"))
    game = next(t["text"] for t in package["tasks"] if t["id"] == "worldstate_extraction")
    tool = " ".join(prompt_text("v1.md").split())
    for sentence in (
        "Erfinde keine Handles und verwende nur solche, die im Ausschnitt wirklich vorkommen.",
        "kombiniere niemals mehrere.",
        "entferne die alte located_in-Beziehung über removed_links und lege die neue in added_links an.",
        "possesses beginnt bei einem Charakter und zeigt auf ein item.",
        "zitiere dort wörtlich die Stelle der Erzählung",
        "Weltregeln, Ziele und Wissen gehören nicht in diese Extraktion.",
        "Für etwas neu Entstandenes vergibst du in new_entities eine eigene kurze local_ref",
    ):
        assert sentence in " ".join(game.split()) and sentence in tool
    assert {"V1", "V2"} <= set(REGISTRY)


def test_v4_sends_three_parallel_calls_and_reports_the_wall_time(tmp_path: Path, monkeypatch) -> None:
    def by_schema(client: s.FakeClient, request: Any):
        properties = request.response_format.schema["properties"]
        client.requests.append(request)
        client._recorder.status = 200
        return ChatResponse(json.dumps({name: [] for name in properties}), "stop", "call1")

    monkeypatch.setattr(s.FakeClient, "complete", by_schema)

    bench, _, _, client = run(tmp_path, ["unbenutzt"], "V4")

    (row,) = [json.loads(x) for x in bench.read_text(encoding="utf-8").splitlines()]
    assert sorted(r.response_format.name for r in client.requests) == [
        "turn_changes_entities", "turn_changes_facts", "turn_changes_relations"
    ]
    assert row["result"]["valid"] is True
    assert len(row["calls"]) == 3
