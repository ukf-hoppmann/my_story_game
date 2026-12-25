"""The parallel benchmark against a local fake of the streaming endpoint."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tools import llm_parallel_bench as bench


class _Handler(BaseHTTPRequestHandler):
    max_tokens: list[int] = []

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.max_tokens.append(body["max_tokens"])
        self.send_response(200)
        self.end_headers()
        usage = {"prompt_tokens": 5, "completion_tokens": body["max_tokens"]}
        for event in ({"choices": [{"delta": {"content": "a"}}]}, {"choices": [], "usage": usage}):
            self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args: object) -> None:
        pass


def test_series_run_and_split_divides_the_work(tmp_path, capsys):
    _Handler.max_tokens = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    target = tmp_path / "out.csv"
    argv = ["--url", f"http://127.0.0.1:{server.server_port}/v1", "--levels", "1,2",
            "--repeat", "1", "--tokens", "100", "--csv", str(target)]
    try:
        code = bench.main(argv)
    finally:
        server.shutdown()

    assert code == 0
    # warm-up, load x1, load x2 (two), split x1, split x2 (two)
    assert _Handler.max_tokens == [100, 100, 100, 100, 100, 50, 50]
    assert len(target.read_text(encoding="utf-8").splitlines()) == 7
    assert "Speedup" in capsys.readouterr().out


def test_speedup_is_relative_to_one_request():
    def batch(series, parallel, wall):
        requests = [bench.RequestResult(series, parallel, 1, True, wall, 0.1, 5, 100)] * parallel
        return bench.BatchResult(series, parallel, 1, wall, requests)

    rows = bench.summarize(
        [batch("load", 1, 10.0), batch("load", 2, 12.5),
         batch("split", 1, 10.0), batch("split", 2, 8.0)]
    )

    speedups = {(row["series"], row["parallel"]): row["speedup"] for row in rows}
    assert speedups[("load", 2)] == 1.6
    assert speedups[("split", 2)] == 1.25
