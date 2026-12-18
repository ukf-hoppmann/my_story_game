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
    assert get(base + "/")[0] == 200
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
