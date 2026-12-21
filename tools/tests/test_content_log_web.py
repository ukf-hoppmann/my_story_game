from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from tools.content_log_web import Handler, LogStore


def line(event: str, n: int, **fields: object) -> str:
    return json.dumps(
        {"event": event, "level": "DEBUG", "timestamp": f"2026-12-18T10:00:0{n}+00:00",
         "run_id": "run1", "input_id": "in1", "content_id": f"c{n}"} | fields
    )


@pytest.fixture
def base(tmp_path: Path) -> Iterator[str]:
    log = tmp_path / "content.jsonl"
    request = {"payload": {"model": "m", "messages": [
        {"role": "system", "content": "Du bist Erzähler."},
        {"role": "user", "content": "Zeile1\nZeile2"}]}}
    log.write_text("\n".join([line("openai_compatible.request", 1, **request),
                              "kaputt", line("generate_story.result", 2, text="Hallo")]) + "\n")
    Handler.store = LogStore(log)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def get(url: str, host: str | None = None) -> tuple[int, str]:
    req = urllib.request.Request(url)
    if host:
        req.add_header("Host", host)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def test_page_and_list(base: str) -> None:
    status, page = get(base + "/")
    assert status == 200 and "Verworfen" in page  # Abschnitt der verworfenen Einträge (TASK-091)
    entries = json.loads(get(base + "/api/entries")[1])
    assert [e["event"] for e in entries] == ["openai_compatible.request", "generate_story.result"]


def test_search_filters(base: str) -> None:
    entries = json.loads(get(base + "/api/entries?q=erz%C3%A4hler")[1])
    assert [e["index"] for e in entries] == [0]


def test_detail_has_sections_per_role(base: str) -> None:
    detail = json.loads(get(base + "/api/entry/0")[1])
    titles = [s["title"] for s in detail["sections"]]
    assert "system" in titles and "user" in titles
    assert any(s["body"] == "Zeile1\nZeile2" for s in detail["sections"])


def test_unknown_entry_and_foreign_host(base: str) -> None:
    assert get(base + "/api/entry/99")[0] == 404
    assert get(base + "/api/entry/abc")[0] == 404
    assert get(base + "/", host="evil.example")[0] == 403


def serve(log: Path, log_file: Path | None = None, analysis_file: Path | None = None) -> str:
    Handler.store = LogStore(log, log_file, analysis_file)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}"


def write(path: Path, rows: list[dict[str, object]]) -> None:
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def test_overview_combines_three_files_with_defaults_next_to_content(tmp_path: Path) -> None:
    ts = "2026-12-18T10:00:0"
    write(tmp_path / "story-game.content.jsonl", [
        {"event": "select_story_turn_context.request", "timestamp": ts + "0+00:00",
         "input_id": "in1", "run_id": "r"},
        {"event": "openai_compatible.request", "timestamp": ts + "1+00:00", "input_id": "in1",
         "run_id": "r", "call_id": "x", "payload": {"response_format":
                                                   {"json_schema": {"name": "turn_changes"}}}},
        {"event": "openai_compatible.raw_response", "timestamp": ts + "5+00:00",
         "input_id": "in1", "run_id": "r", "call_id": "x", "status_code": 200, "body": "{}"},
    ])
    write(tmp_path / "story-game.log", [
        {"event": "llm.call", "call_id": "x", "result": "error", "error_kind": "incomplete",
         "finish_reason": "length", "http_status": 200, "duration_ms": 4000}])
    write(tmp_path / "story-game.debug.jsonl", [])
    base_url = serve(tmp_path / "story-game.content.jsonl")
    data = json.loads(get(base_url + "/api/overview")[1])
    assert data["files"] == {"log": True, "analysis": True}
    attempt = data["groups"][0]["attempts"][0]
    assert attempt["status"] == "failed" and attempt["label"] == "Extraktion abgebrochen (Limit)"
    assert [i["type"] for i in attempt["items"]] == ["step", "call"]

    failures = json.loads(get(base_url + "/api/overview?failed=1")[1])
    assert [i["type"] for i in failures["groups"][0]["attempts"][0]["items"]] == ["call"]
    found = json.loads(get(base_url + "/api/overview?q=nichts-passt")[1])
    assert found["groups"] == []


def test_overview_without_extra_files_and_explicit_paths(tmp_path: Path) -> None:
    write(tmp_path / "c.jsonl", [{"event": "generate_story.result", "timestamp":
                                  "2026-12-18T10:00:00+00:00", "input_id": "in1"}])
    base_url = serve(tmp_path / "c.jsonl", tmp_path / "nope.log", tmp_path / "nope.jsonl")
    data = json.loads(get(base_url + "/api/overview")[1])
    assert data["files"] == {"log": False, "analysis": False}
    assert data["groups"][0]["attempts"][0]["items"][0]["label"] == "Story erzeugen"
    other = tmp_path / "other"
    other.mkdir()
    write(other / "l.log", [{"event": "model_call_failed", "task": "story",
                             "input_id": "in1", "timestamp": "2026-12-18T10:00:01+00:00"}])
    data = json.loads(get(serve(tmp_path / "c.jsonl", other / "l.log") + "/api/overview")[1])
    assert data["files"]["log"] is True
    assert data["groups"][0]["attempts"][0]["status"] == "failed"


def insight_dir(tmp_path: Path, with_extras: bool = True) -> str:
    ts = "2026-12-18T10:00:%02d+00:00"
    ids = {"input_id": "in1", "run_id": "r"}
    request = {"event": "openai_compatible.request", "timestamp": ts % 1, **ids, "call_id": "x",
               "payload": {"model": "m", "messages": [{"role": "system", "content": "SYS"},
                                                      {"role": "user", "content": "USR"}],
                           "response_format": {"json_schema": {"name": "turn_changes"}}}}
    answer = {"event": "openai_compatible.raw_response", "timestamp": ts % 5, **ids,
              "call_id": "x", "status_code": 200,
              "body": json.dumps({"choices": [{"message": {"content": "ANS"}}]})}
    write(tmp_path / "story-game.content.jsonl", [
        {"event": "select_story_turn_context.request", "timestamp": ts % 0, **ids},
        request, answer,
        {"event": "approve_story_turn_changes.dropped", "timestamp": ts % 6, **ids,
         "content_id": "d1", "area": "added_links", "index": 0, "reason": "grund",
         "item": {"kind": "possesses"}},
    ])
    if with_extras:
        write(tmp_path / "story-game.log", [
            {"event": "llm.call", "call_id": "x", "result": "ok", "http_status": 200,
             "duration_ms": 4000, "prompt_tokens": 10, "completion_tokens": 4,
             "reasoning_tokens": 2, "model": "m"},
            {"event": "proposal_item_dropped", "timestamp": ts % 6, **ids, "area": "added_links",
             "index": 0, "cause": "invariant", "code": "possesses_source_not_actor",
             "content_id": "d1"},
            {"event": "proposal_partially_approved", "timestamp": ts % 6, **ids,
             "approved": 3, "dropped": 1}])
    return serve(tmp_path / "story-game.content.jsonl")


def test_insight_endpoints(tmp_path: Path) -> None:
    url = insight_dir(tmp_path)
    turns = json.loads(get(url + "/api/turns")[1])
    assert turns["rows"][0]["turn"] == "in1:1" and turns["rows"][0]["dropped"] == 1
    assert turns["kpis"]["approved"] == 3 and turns["files"] == {"log": True, "analysis": False}
    dropped = json.loads(get(url + "/api/dropped?code=possesses_source_not_actor&turn=in1:1")[1])
    assert dropped["rows"][0]["text"] == "kind: possesses" and dropped["rows"][0]["rule_help"]
    assert json.loads(get(url + "/api/dropped?area=scene")[1])["rows"] == []
    calls = json.loads(get(url + "/api/calls")[1])["rows"]
    assert calls[0]["call_id"] == "x" and calls[0]["thinking_share"] == 0.5
    grid = json.loads(get(url + "/api/texts?turn=in1&attempt=1")[1])
    assert grid["steps"][0]["parts"]["system"]["text"] == "SYS"
    assert grid["steps"][0]["parts"]["answer"]["text"] == "ANS"
    assert json.loads(get(url + "/api/texts?turn=nope&attempt=1")[1])["steps"] == []
    assert get(url + "/api/texts?turn=in1&attempt=x")[0] == 400
    glossary = json.loads(get(url + "/api/glossary")[1])
    assert "link_self_reference" in glossary["rules"] and glossary["causes"]


def test_insight_endpoints_without_extra_files(tmp_path: Path) -> None:
    url = insight_dir(tmp_path, with_extras=False)
    turns = json.loads(get(url + "/api/turns")[1])
    assert turns["files"] == {"log": False, "analysis": False}
    assert turns["rows"][0]["dropped"] == 0 and turns["rows"][0]["approved"] is None
    assert json.loads(get(url + "/api/dropped")[1])["rows"] == []
    assert json.loads(get(url + "/api/calls")[1])["rows"][0]["duration_s"] == 4


def test_insight_endpoints_reject_foreign_host(tmp_path: Path) -> None:
    url = insight_dir(tmp_path)
    assert get(url + "/api/turns", host="evil.example")[0] == 403
