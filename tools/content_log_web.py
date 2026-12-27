"""Browse the debug content file in a small local web UI.

Independent of the backend (it is not imported by it): reads
``story-game.content.jsonl`` (and its rotated files) like
``tools.content_log_view`` and serves a single page on ``127.0.0.1`` where
entries are listed per input and attempt (a model call is one row), enriched
with status from ``story-game.log`` and ``story-game.debug.jsonl`` (both
optional), filtered, searched and opened one at a time with every section
(system prompt, user prompt, schema, response, reasoning, usage) on its own.
The files are re-read on every change, so the page can stay open while the
game runs. The tool only reads.

The page shows prompts and story text. It is for the owner only: the server
binds to the local machine and refuses foreign ``Host`` headers.

Usage, from the repository root::

    python -m tools.content_log_web [Backend/logs/story-game.content.jsonl]
    python -m tools.content_log_web --port 8765 --open
    python -m tools.content_log_web --log-file x/story-game.log --analysis-file x/story-game.debug.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import webbrowser
from collections.abc import Callable, Sequence
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from tools.content_log_prompts import DEFAULT_PROMPTS, PromptBlocks, mark_grid, segments_for
from tools.content_log_glossary import (
    AREA_LABELS,
    CAUSE_HELP,
    CAUSE_LABELS,
    COLUMN_HELP,
    KPI_HELP,
    PART_HELP,
    RULE_HELP,
    STATUS_HELP,
)
from tools.content_log_insights import (
    call_rows,
    dropped_rows,
    kpis,
    text_grid,
    turn_detail,
    turn_rows,
)
from tools.content_log_overview import build_overview, filter_overview
from tools.content_log_view import DEFAULT_LOG, ID_FIELDS, read_entries, sections_for
from tools.llm_log_report import log_files

LOG_NAME = "story-game.log"
ANALYSIS_NAME = "story-game.debug.jsonl"

PAGE = Path(__file__).with_name("content_log_web.html")
LOCAL_HOSTS = {"127.0.0.1", "localhost", "[::1]"}


class LogStore:
    """The parsed entries of the three log files, reloaded when one changed.

    The operational log and the analysis file are optional: they default to
    their usual names next to the content file, and missing files only mean
    less information.
    """

    def __init__(
        self, log: Path, log_file: Path | None = None, analysis_file: Path | None = None
    ) -> None:
        self._log = log
        self._log_file = log_file or log.parent / LOG_NAME
        self._analysis_file = analysis_file or log.parent / ANALYSIS_NAME
        self._lock = threading.Lock()
        self._stamp: tuple[tuple[str, int, int], ...] | None = None
        self._entries: list[dict[str, object]] = []
        self._haystacks: list[str] = []
        self._groups: list[dict[str, object]] = []
        self._present = {"log": False, "analysis": False}

    def _stat(self, files: list[Path]) -> list[tuple[str, int, int]]:
        stamp = []
        for f in files:
            try:
                info = f.stat()
            except OSError:
                continue
            stamp.append((str(f), info.st_mtime_ns, info.st_size))
        return stamp

    def _refresh(self) -> None:
        content = log_files(self._log)
        extra = log_files(self._log_file), log_files(self._analysis_file)
        stamp = tuple(self._stat(content + extra[0] + extra[1]))
        if stamp == self._stamp:
            return
        self._entries = list(read_entries(content))
        self._haystacks = [json.dumps(e, ensure_ascii=False).lower() for e in self._entries]
        operational, analysis = (list(read_entries(files)) for files in extra)
        self._groups = build_overview(self._entries, operational, analysis)
        self._present = {"log": bool(extra[0]), "analysis": bool(extra[1])}
        self._stamp = stamp

    def entries(self) -> tuple[list[dict[str, object]], list[str]]:
        with self._lock:
            self._refresh()
            return self._entries, self._haystacks

    def insight(self, build: Callable[[list[dict[str, object]], list[dict[str, object]]], object]) -> dict[str, object]:
        """Run a view function on the current overview and add the file notes."""

        with self._lock:
            self._refresh()
            return {"files": dict(self._present), "entries": len(self._entries),
                    **build(self._groups, self._entries)}  # type: ignore[arg-type]

    def overview(self, query: str, only_failures: bool) -> dict[str, object]:
        with self._lock:
            self._refresh()
            needle = query.strip().lower()
            matching = (
                {i for i, h in enumerate(self._haystacks) if needle in h} if needle else None
            )
            return {
                "groups": filter_overview(self._groups, matching, only_failures),
                "files": dict(self._present),
                "entries": len(self._entries),
            }


def summary(index: int, entry: dict[str, object]) -> dict[str, object]:
    result: dict[str, object] = {
        "index": index,
        "timestamp": entry.get("timestamp"),
        "event": entry.get("event"),
        "level": entry.get("level"),
    }
    for field in ID_FIELDS:
        result[field] = entry.get(field)
    return result


def detail(index: int, entry: dict[str, object], blocks: list[tuple[str, str]]) -> dict[str, object]:
    return {
        **summary(index, entry),
        "sections": [
            {"title": t, "body": b, "json": j, "segments": segments_for(t, b, blocks)}
            for t, b, j in sections_for(entry, True)
        ],
        "raw": entry,
    }


def _turns(groups, content, one, number):  # noqa: ANN001, ARG001
    rows = turn_rows(groups)
    return {"rows": rows, "kpis": kpis(rows)}


def _glossary(groups, content, one, number):  # noqa: ANN001, ARG001
    return {"rules": RULE_HELP, "causes": CAUSE_HELP, "cause_labels": CAUSE_LABELS,
            "area_labels": AREA_LABELS, "status": STATUS_HELP, "kpi": KPI_HELP,
            "columns": COLUMN_HELP, "parts": PART_HELP}


INSIGHTS: dict[str, Callable[..., dict[str, object]]] = {
    "/api/turns": _turns,
    "/api/dropped": lambda g, c, one, n: dropped_rows(
        g, one("code"), one("area"), one("cause"), one("turn")),
    "/api/calls": lambda g, c, one, n: {"rows": call_rows(g)},
    "/api/texts": lambda g, c, one, n: text_grid(g, c, one("turn") or "", int(n or 1)),
    "/api/glossary": _glossary,
    "/api/turn": lambda g, c, one, n: turn_detail(g, c, one("turn") or ""),
}


class Handler(BaseHTTPRequestHandler):
    store: LogStore
    prompts = PromptBlocks()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        if host not in LOCAL_HOSTS:
            self._json({"error": "forbidden host"}, HTTPStatus.FORBIDDEN)
            return
        url = urlparse(self.path)
        if url.path == "/":
            self._send(HTTPStatus.OK, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/api/overview":
            params = parse_qs(url.query)
            self._json(
                self.store.overview(
                    params.get("q", [""])[0], params.get("failed", [""])[0] == "1"
                )
            )
        elif url.path.startswith("/api/") and url.path in INSIGHTS:
            self._insight(url.path, parse_qs(url.query))
        elif url.path == "/api/entries":
            self._entries(parse_qs(url.query).get("q", [""])[0])
        elif url.path.startswith("/api/entry/"):
            self._entry(url.path.removeprefix("/api/entry/"))
        else:
            self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    def _insight(self, path: str, params: dict[str, list[str]]) -> None:
        def one(name: str) -> str | None:
            return params.get(name, [""])[0] or None

        number = one("attempt")
        if path == "/api/texts" and number is not None and not number.isdigit():
            self._json({"error": "attempt must be a number"}, HTTPStatus.BAD_REQUEST)
            return
        result = self.store.insight(
            lambda groups, content: INSIGHTS[path](groups, content, one, number) or {"missing": True})
        if result.get("missing"):
            self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            return
        grid = result if path == "/api/texts" else result.get("grid")
        if grid:
            mark_grid(grid, self.prompts.load())
        self._json(result)

    def _entries(self, query: str) -> None:
        entries, haystacks = self.store.entries()
        needle = query.strip().lower()
        self._json(
            [
                summary(i, e)
                for i, (e, h) in enumerate(zip(entries, haystacks, strict=True))
                if not needle or needle in h
            ]
        )

    def _entry(self, raw_index: str) -> None:
        entries, _ = self.store.entries()
        if not raw_index.isdigit() or int(raw_index) >= len(entries):
            self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            return
        index = int(raw_index)
        self._json(detail(index, entries[index], self.prompts.load()))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("log", nargs="?", type=Path, default=DEFAULT_LOG)
    parser.add_argument(
        "--log-file", type=Path, help=f"Betriebslog (Standard: {LOG_NAME} neben der Inhaltsdatei)"
    )
    parser.add_argument(
        "--analysis-file",
        type=Path,
        help=f"Analysedatei (Standard: {ANALYSIS_NAME} neben der Inhaltsdatei)",
    )
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="Browser öffnen")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    if not log_files(arguments.log):
        print(f"Keine Inhaltsdatei gefunden: {arguments.log}", file=sys.stderr)
        return 2
    Handler.store = LogStore(arguments.log, arguments.log_file, arguments.analysis_file)
    server = ThreadingHTTPServer(("127.0.0.1", arguments.port), Handler)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Inhaltslog-Ansicht: {url}  (Strg+C beendet)")
    if arguments.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
