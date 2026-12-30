"""Spielnamen, Zugnummern, Status ohne Zug, Dauerformat und Zug-Detail (STORY-021).

Alle Logs hier sind erfunden; es werden nie echte Logdateien gelesen.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from tools.content_log_format import format_duration
from tools.content_log_insights import call_rows, dropped_rows, text_grid, turn_detail, turn_rows
from tools.content_log_overview import build_overview
from tools.content_log_web import Handler, LogStore
from tools.tests.test_content_log_insights import DONE, DROP_LOG, DROPS
from tools.tests.test_content_log_overview import (
    ANALYSIS,
    CONTENT,
    LOG,
    at,
    content,
    request,
    response,
)

NAME = {"event": "game_run.name", "level": "DEBUG", "timestamp": at(0), "run_id": "run1",
        "input_id": "in1", "content_id": "n1", "name": "Der alte Magier"}
STARTS = [
    {"event": "play_story_turn.start", "timestamp": at(0), "run_id": "run1", "input_id": "in1",
     "turn_number": 3},
    {"event": "play_story_turn.start", "timestamp": at(9, 14), "run_id": "run1",
     "input_id": "in1", "turn_number": 3},
]


def named(extra_content=(), extra_analysis=(), extra_log=()):
    return build_overview(
        [NAME, *CONTENT, *extra_content], [*LOG, *extra_log], [*STARTS, *extra_analysis])


def test_turn_attempts_get_name_turn_and_attempt_labels() -> None:
    rows = [r for r in turn_rows(named()) if r["kind"] == "input"]
    assert [r["title"] for r in rows] == [
        "Der alte Magier · Zug 3 · Versuch 1 von 2",
        "Der alte Magier · Zug 3 · Versuch 2 von 2",
    ]
    assert rows[0]["name"] == "Der alte Magier" and rows[0]["turn_number"] == 3


def test_name_entries_are_metadata_and_not_shown_as_steps() -> None:
    groups = named()
    events = [i.get("event") for g in groups for a in g["attempts"] for i in a["items"]]
    assert "game_run.name" not in events


def test_logs_without_name_entries_keep_the_id_labels() -> None:
    rows = turn_rows(build_overview(CONTENT, LOG, ANALYSIS))
    assert all(r["title"] is None and r["name"] is None for r in rows)


def test_a_name_without_turn_number_still_labels_the_attempt() -> None:
    old_analysis = [{k: v for k, v in e.items() if k != "turn_number"} for e in STARTS]
    rows = turn_rows(build_overview([NAME, *CONTENT], LOG, old_analysis))
    assert rows[0]["title"] == "Der alte Magier · Versuch 1 von 2"


def test_game_start_request_is_named_through_the_proposal_chain() -> None:
    chain = [
        {"event": "propose_game_run.done", "timestamp": at(20, 5), "request_id": "req1",
         "proposal_id": "p1"},
        {"event": "confirm_game_run_proposal.start", "timestamp": at(22), "request_id": "req2",
         "proposal_id": "p1"},
        {"event": "confirm_game_run_proposal.done", "timestamp": at(22, 1), "request_id": "req2",
         "run_id": "run9", "success": True},
    ]
    confirmed = {"event": "game_run.name", "timestamp": at(22), "request_id": "req2",
                 "run_id": "run9", "name": "Die Küstenstadt", "content_id": "n9"}
    groups = build_overview([*CONTENT, confirmed], LOG, [*ANALYSIS, *chain])
    start = next(r for r in turn_rows(groups) if r["input"] == "req1")
    assert start["title"] == "Die Küstenstadt · Spielstart"
    assert all(r["input"] != "req2" for r in turn_rows(groups))  # the confirm name is no group


def test_scene_image_request_is_named_from_its_own_name_entry() -> None:
    scene = [
        {"event": "game_run.name", "timestamp": at(30), "request_id": "req5", "run_id": "run1",
         "name": "Der alte Magier", "content_id": "n5"},
        {"event": "openai_compatible.request", "timestamp": at(30, 1), "request_id": "req5",
         "call_id": "s1", "payload": {"model": "m", "messages": []}},
        {"event": "openai_compatible.raw_response", "timestamp": at(30, 4), "request_id": "req5",
         "call_id": "s1", "status_code": 200, "body": "{}"},
    ]
    rows = turn_rows(build_overview([NAME, *CONTENT, *scene], LOG, STARTS))
    row = next(r for r in rows if r["input"] == "req5")
    assert row["title"] == "Der alte Magier · Szenenbild"


def _request_group(entries: list[dict], log: list[dict]) -> dict:
    groups = build_overview(entries, log, [])
    return next(r for r in turn_rows(groups) if r["input"] == "reqx")


def _call(call_id: str, second: int, answered: bool, status: int = 200) -> list[dict]:
    base = {"request_id": "reqx"}
    out = [{"event": "openai_compatible.request", "timestamp": at(40, second), "call_id": call_id,
            "payload": {"response_format": {"json_schema": {"name": "story_initialization"}}},
            **base}]
    if answered:
        out.append({"event": "openai_compatible.raw_response", "timestamp": at(40, second + 1),
                    "call_id": call_id, "status_code": status, "body": "{}", **base})
    return out


def test_non_turn_request_is_done_when_all_calls_were_answered() -> None:
    row = _request_group([*_call("x1", 0, True), *_call("x2", 5, True)], [])
    assert (row["status"], row["label"]) == ("done", "fertig")


def test_non_turn_request_fails_on_an_error_call() -> None:
    row = _request_group([*_call("x1", 0, True, status=400)], [])
    assert row["status"] == "failed"


def test_non_turn_request_still_waiting_is_running() -> None:
    row = _request_group([*_call("x1", 0, True), *_call("x2", 5, False)], [])
    assert (row["status"], row["label"]) == ("running", "läuft")


@pytest.mark.parametrize(
    ("seconds", "text"),
    [(None, "–"), (0, "0,0 s"), (5, "5,0 s"), (5.04, "5,0 s"), (9.95, "10 s"), (9.94, "9,9 s"),
     (10, "10 s"), (59.4, "59 s"), (59.5, "1 min 00 s"), (60, "1 min 00 s"), (125, "2 min 05 s"),
     (3600, "60 min 00 s")],
)
def test_duration_format_is_german_and_uniform(seconds: float | None, text: str) -> None:
    assert format_duration(seconds) == text


def test_the_page_uses_the_same_duration_format() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node nicht verfügbar")
    html = Path("tools/content_log_web.html").read_text(encoding="utf-8")
    start = html.index("const fmtDur")
    source = html[start:html.index("\nconst num", start)]
    samples = [None, 0, 5, 5.04, 9.95, 9.94, 10, 59.4, 59.5, 60, 125, 3600]
    script = f"{source}\nconsole.log(JSON.stringify({json.dumps(samples)}.map(fmtDur)));"
    out = subprocess.run([node, "-e", script], capture_output=True, text=True, check=True)
    assert json.loads(out.stdout) == [format_duration(s) for s in samples]


def detail_groups():
    return build_overview(
        [NAME, *CONTENT, *DROPS],
        [e for e in LOG if e["event"] != "proposal_item_dropped"] + DROP_LOG,
        [*STARTS, *DONE])


def test_turn_detail_header_steps_grid_and_neighbours() -> None:
    content_entries = [NAME, *CONTENT, *DROPS]
    groups = detail_groups()
    detail = turn_detail(groups, content_entries, "in1:2")
    assert detail["title"] == "Der alte Magier · Zug 3 · Versuch 2 von 2"
    assert detail["status"] == "done" and detail["dropped_count"] == 2
    assert detail["prev"] == "in1:1" and detail["next"] == "req1:1"
    assert detail["grid"]["turn"] == "in1:2"
    assert all(s["type"] in {"call", "step"} for s in detail["steps"])
    assert {d["code"] for d in detail["dropped"]} == {"possesses_source_not_actor", ""}
    first = turn_detail(groups, content_entries, "in1:1")
    assert first["prev"] is None
    assert [s["label"] for s in first["steps"] if s["type"] == "call"] == ["Story erzeugen", "Extraktion"]
    assert first["steps"][0]["duration_s"] == 58


def test_turn_detail_of_an_unknown_turn_is_none() -> None:
    assert turn_detail(detail_groups(), [], "nope:1") is None


def test_titles_reach_calls_drops_and_the_text_grid() -> None:
    groups = detail_groups()
    content_entries = [NAME, *CONTENT, *DROPS]
    assert all(r["title"] for r in call_rows(groups) if r["input"] == "in1")
    assert all(r["title"] for r in dropped_rows(groups)["rows"])
    assert text_grid(groups, content_entries, "in1", 2)["title"] == (
        "Der alte Magier · Zug 3 · Versuch 2 von 2")


def test_turn_endpoint_serves_the_detail(tmp_path: Path) -> None:
    log = tmp_path / "story-game.content.jsonl"
    log.write_text("\n".join(json.dumps(e) for e in [NAME, *CONTENT, *DROPS]) + "\n")
    (tmp_path / "story-game.debug.jsonl").write_text(
        "\n".join(json.dumps(e) for e in [*STARTS, *DONE]) + "\n")
    Handler.store = LogStore(log)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(base + "/api/turn?turn=in1:1") as r:
            body = json.loads(r.read())
        assert body["title"].startswith("Der alte Magier · Zug 3")
        with pytest.raises(urllib.error.HTTPError) as missing:
            urllib.request.urlopen(base + "/api/turn?turn=nope:1")
        assert missing.value.code == 404
    finally:
        server.shutdown()
        server.server_close()


def test_the_page_keeps_the_open_attempt_in_the_url_hash() -> None:
    html = Path("tools/content_log_web.html").read_text(encoding="utf-8")
    assert "location.hash" in html and "hashchange" in html
    assert "vorheriger Versuch" in html and "nächster Versuch" in html and "zurück zur Liste" in html


@pytest.mark.parametrize(
    "world_schemas",
    [["world_initialization"], ["turn_changes"],
     ["turn_changes_entities", "turn_changes_relations", "turn_changes_facts"]],
    ids=["old_log", "one_call", "three_calls"],
)
def test_the_world_calls_of_a_game_start_belong_to_it(world_schemas: list[str]) -> None:
    """Old logs have their own schema; now the start uses the turn extraction."""
    named_start = [{"event": "game_run.name", "timestamp": at(40), "request_id": "reqx",
                    "run_id": "run7", "name": "Neustart", "content_id": "n7"}]
    calls = list(_call("x0", 0, True))
    for position, schema in enumerate(world_schemas, start=1):
        request_entry, answer = _call(f"x{position}", position * 2, True)
        request_entry["payload"] = {"response_format": {"json_schema": {"name": schema}}}
        calls += [request_entry, answer]

    row = _request_group([*named_start, *calls], [])

    assert row["title"] == "Neustart · Spielstart"
    assert (row["status"], row["label"]) == ("done", "fertig")
