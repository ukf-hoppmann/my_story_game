from __future__ import annotations

import json

from tools.content_log_insights import call_rows, dropped_rows, kpis, text_grid, turn_rows
from tools.content_log_overview import build_overview
from tools.tests.test_content_log_overview import (
    ANALYSIS,
    CONTENT,
    LOG,
    at,
    content,
    llm_call,
    request,
    response,
)

DROPS = [
    content("approve_story_turn_changes.dropped", at(9, 41), content_id="c1",
            area="added_links", index=1, reason="Nur Akteure können Gegenstände besitzen",
            item={"source_ref": "e4", "target_ref": "ne1", "kind": "possesses"}),
    content("approve_story_turn_changes.dropped", at(9, 41), content_id="c2",
            area="added_facts", index=0, reason=None, item={"statement": "Der Wald ist dunkel."}),
]
DROP_LOG = [
    {"event": "proposal_item_dropped", "timestamp": at(9, 41), "run_id": "run1",
     "input_id": "in1", "area": "added_links", "index": 1, "cause": "invariant",
     "code": "possesses_source_not_actor", "content_id": "c1", "link_kind": "possesses",
     "source_kind": "location", "target_kind": "item", "source_new": False, "target_new": True},
    {"event": "proposal_item_dropped", "timestamp": at(9, 41), "run_id": "run1",
     "input_id": "in1", "area": "added_facts", "index": 0, "cause": "dependency",
     "dependency_area": "new_entities", "dependency_index": 0, "content_id": "c2"},
    {"event": "proposal_partially_approved", "timestamp": at(9, 41), "run_id": "run1",
     "input_id": "in1", "approved": 14, "dropped": 2},
]
DONE = [{"event": "play_story_turn.done", "timestamp": at(9, 50), "run_id": "run1",
         "input_id": "in1"}]


def groups() -> list[dict]:
    return build_overview(
        [*CONTENT, *DROPS],
        [e for e in LOG if e["event"] != "proposal_item_dropped"] + DROP_LOG,
        [*ANALYSIS, *DONE])


def test_turn_rows_one_per_attempt_with_durations_and_counts() -> None:
    rows = [r for r in turn_rows(groups()) if r["kind"] == "input"]
    first, second = rows
    assert (first["turn"], first["number"], first["total"]) == ("in1:1", 1, 2)
    assert first["status"] == "failed"
    assert first["story_s"] == 58 and first["extraction_s"] == 120
    assert first["thinking_tokens"] == 60
    assert first["dropped"] == 0 and first["approved"] is None
    assert second["status"] == "done"
    assert (second["approved"], second["dropped"]) == (14, 2)


def test_turn_rows_without_extra_files() -> None:
    rows = turn_rows(build_overview(CONTENT, [], []))
    assert rows and rows[0]["story_s"] == 58 and rows[0]["thinking_tokens"] is None


def test_kpis_use_only_finished_attempts_and_known_numbers() -> None:
    result = kpis(turn_rows(groups()))
    assert result["approved"] == 14 and result["dropped"] == 2
    assert result["finished"] == 1
    empty = kpis([])
    assert empty["avg_duration_s"] is None and empty["extraction_share"] is None


def test_dropped_rows_filters_and_facets() -> None:
    g = groups()
    everything = dropped_rows(g)
    assert [r["code"] for r in everything["rows"]] == ["possesses_source_not_actor", ""]
    row = everything["rows"][0]
    assert row["turn"] == "in1:2" and row["content_id"] == "c1"
    assert row["kinds"]["link_kind"] == "possesses" and row["rule_help"]
    assert row["cause_label"] == "Regelverstoß" and row["area_label"] == "Beziehungen"
    assert everything["codes"] == [{"code": "", "count": 1},
                                   {"code": "possesses_source_not_actor", "count": 1}]
    assert [r["area"] for r in dropped_rows(g, code="_none")["rows"]] == ["added_facts"]
    only_code = dropped_rows(g, code="possesses_source_not_actor")["rows"]
    assert [r["area"] for r in only_code] == ["added_links"]
    assert [r["area"] for r in dropped_rows(g, area="added_facts")["rows"]] == ["added_facts"]
    assert [r["cause"] for r in dropped_rows(g, cause="dependency")["rows"]] == ["dependency"]
    assert dropped_rows(g, turn="in1:1")["rows"] == []
    dep = dropped_rows(g, cause="dependency")["rows"][0]
    assert (dep["dependency_area"], dep["dependency_index"]) == ("new_entities", 0)


def test_call_rows_sorted_by_duration_with_thinking_share() -> None:
    rows = call_rows(groups())
    durations = [r["duration_s"] for r in rows if r["duration_s"] is not None]
    assert durations == sorted(durations, reverse=True)
    top = rows[0]
    assert top["call_id"] == "b" and top["badge"] == "Limit erreicht" and top["turn"] == "in1:1"
    story = next(r for r in rows if r["call_id"] == "a")
    assert story["prompt_tokens"] == 900 and story["answer_tokens"] == 120
    assert story["thinking_share"] == 0.5 and story["slow"] is False


def body(content_text: str, reasoning: str | None = None) -> str:
    message = {"content": content_text} | ({"reasoning_content": reasoning} if reasoning else {})
    return json.dumps({"choices": [{"message": message}], "usage": {}})


def reply(call_id: str, ts: str, text: str) -> dict:
    entry = response(call_id, ts)
    entry["body"] = text
    return entry


def grid_content() -> list[dict]:
    req = request("a", at(0, 2), "story_generation")
    req["payload"]["messages"] = [{"role": "system", "content": "SYS"},
                                  {"role": "user", "content": "USER"}]
    ext = request("b", at(1, 2), "turn_changes")
    ext["payload"]["messages"] = [{"role": "system", "content": "S2"},
                                  {"role": "user", "content": "U2"}]
    return [
        content("select_story_turn_context.request", at(0)),
        req, reply("a", at(1, 0), body("Erzählung", "Gedanken")),
        content("generate_story.result", at(1, 1), text="Fertige Story"),
        ext, reply("b", at(3, 2), body('{"x":1}')),
        content("approve_story_turn_changes.approved", at(3, 5)),
    ]


def test_text_grid_parts_in_fixed_order_with_sizes_and_missing_parts() -> None:
    g = build_overview(grid_content(), [], [])
    grid = text_grid(g, grid_content(), "in1", 1)
    assert [s["label"] for s in grid["steps"]] == ["Story erzeugen", "Extraktion"]
    assert grid["parts"] == ["system", "user", "reasoning", "answer", "result"]
    story, extraction = grid["steps"]
    assert story["parts"]["system"] == {"size": 3, "text": "SYS"}
    assert story["parts"]["reasoning"]["text"] == "Gedanken"
    assert story["parts"]["answer"]["text"] == "Erzählung"
    assert "Fertige Story" in story["parts"]["result"]["text"]
    assert extraction["parts"]["reasoning"] is None
    assert extraction["parts"]["answer"]["size"] == len(extraction["parts"]["answer"]["text"])


def test_text_grid_result_of_extraction_names_counts() -> None:
    log = [{"event": "proposal_partially_approved", "timestamp": at(3, 6), "run_id": "run1",
            "input_id": "in1", "approved": 14, "dropped": 2}]
    g = build_overview(grid_content(), log, [])
    extraction = text_grid(g, grid_content(), "in1", 1)["steps"][1]
    assert extraction["parts"]["result"]["text"].startswith("14 übernommen, 2 verworfen")
    plain = text_grid(build_overview(grid_content(), [], []), grid_content(), "in1", 1)
    assert "Freigabe" in plain["steps"][1]["parts"]["result"]["text"]


def test_text_grid_unknown_turn_is_empty() -> None:
    assert text_grid(groups(), CONTENT, "nope", 1)["steps"] == []


def test_llm_call_builder_still_importable() -> None:
    assert llm_call("x", at(0))["call_id"] == "x"


def test_counts_come_from_proposal_approved_without_double_counting() -> None:
    both = [*DROP_LOG, {"event": "proposal_approved", "timestamp": at(9, 41), "run_id": "run1",
                        "input_id": "in1", "approved": 14, "dropped": 2}]
    overview = build_overview(
        [*CONTENT, *DROPS],
        [e for e in LOG if e["event"] != "proposal_item_dropped"] + both,
        [*ANALYSIS, *DONE])
    second = [r for r in turn_rows(overview) if r["kind"] == "input"][1]
    assert (second["approved"], second["dropped"]) == (14, 2)


def test_a_turn_without_drops_still_shows_its_approved_count() -> None:
    clean = [{"event": "proposal_approved", "timestamp": at(9, 41), "run_id": "run1",
              "input_id": "in1", "approved": 9, "dropped": 0}]
    overview = build_overview(
        CONTENT, [e for e in LOG if e["event"] != "proposal_item_dropped"] + clean,
        [*ANALYSIS, *DONE])
    second = [r for r in turn_rows(overview) if r["kind"] == "input"][1]
    assert (second["approved"], second["dropped"]) == (9, 0)
