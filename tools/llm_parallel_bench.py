#!/usr/bin/env python3
"""Measure how fast LM Studio serves 1 to 4 parallel requests.

Two series:

* ``load``  - every request generates ``--tokens`` tokens. Shows the throughput
  gain of parallel requests.
* ``split`` - ``--tokens`` is the total amount of work, divided among the
  requests. Shows whether splitting one call into N parallel calls saves time.

Standard library only. The prompts are synthetic; no game data is used.

    python tools/llm_parallel_bench.py
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import asdict, dataclass, fields

DEFAULT_MODEL = "gemma-4-e4b-uncensored-hauhaucs-aggressive"
DEFAULT_URL = "http://localhost:1234/v1"
CHARS_PER_TOKEN = 4  # rough, only used to size the filler input

# No proxy: LM Studio runs locally or in the own network.
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


@dataclass
class RequestResult:
    series: str
    parallel: int
    repeat: int
    ok: bool
    duration_s: float
    first_token_s: float | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    error: str = ""


@dataclass
class BatchResult:
    series: str
    parallel: int
    repeat: int
    wall_s: float
    requests: list[RequestResult]


def build_messages(input_tokens: int) -> list[dict[str, str]]:
    """A unique prefix per request keeps the server's prompt cache out."""
    sentence = "Die Stadt am Fluss hat einen Markt, eine Bruecke und einen Turm. "
    filler = sentence * max(0, input_tokens * CHARS_PER_TOKEN // len(sentence))
    return [
        {"role": "system", "content": f"Lauf {uuid.uuid4().hex}. {filler}"},
        {
            "role": "user",
            "content": "Zaehle ausfuehrlich und in ganzen Saetzen alles auf, was "
            "in dieser Stadt passieren koennte. Hoere nicht von selbst auf.",
        },
    ]


def send(args: argparse.Namespace, max_tokens: int) -> dict:
    """One streamed chat completion; returns timing and token counts."""
    body = {
        "model": args.model,
        "messages": build_messages(args.input_tokens),
        "max_tokens": max_tokens,
        "temperature": args.temperature,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if args.reasoning_effort:
        body["reasoning_effort"] = args.reasoning_effort
    request = urllib.request.Request(
        f"{args.url.rstrip('/')}/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    started = time.perf_counter()
    first = None
    usage: dict = {}
    chunks = 0
    with _OPENER.open(request, timeout=args.timeout) as response:
        for raw in response:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            event = json.loads(data)
            if "error" in event:
                raise RuntimeError(str(event["error"]))
            usage = event.get("usage") or usage
            for choice in event.get("choices") or []:
                delta = choice.get("delta") or {}
                if any(delta.get(k) for k in ("content", "reasoning_content", "reasoning")):
                    chunks += 1
                    if first is None:
                        first = time.perf_counter() - started
    if not chunks:
        raise RuntimeError("Antwort ohne Text")
    return {
        "duration_s": time.perf_counter() - started,
        "first_token_s": first,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        # Without usage data one chunk counts as one token.
        "completion_tokens": usage.get("completion_tokens", chunks),
    }


def run_batch(
    args: argparse.Namespace, series: str, parallel: int, repeat: int
) -> BatchResult:
    """Start ``parallel`` requests at the same moment and wait for all."""
    max_tokens = args.tokens if series == "load" else max(1, args.tokens // parallel)
    barrier = threading.Barrier(parallel + 1)
    results: list[RequestResult] = []

    def worker() -> None:
        barrier.wait()
        started = time.perf_counter()
        try:
            measured = send(args, max_tokens)
            result = RequestResult(series, parallel, repeat, True, **measured)
        except (OSError, ValueError, RuntimeError) as error:
            detail = str(error)
            if isinstance(error, urllib.error.HTTPError):
                detail += " " + error.read().decode("utf-8", "replace")[:300]
            result = RequestResult(
                series, parallel, repeat, False, time.perf_counter() - started, error=detail
            )
        results.append(result)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(parallel)]
    for thread in threads:
        thread.start()
    barrier.wait()
    started = time.perf_counter()
    for thread in threads:
        thread.join()
    return BatchResult(series, parallel, repeat, time.perf_counter() - started, results)


def summarize(batches: list[BatchResult]) -> list[dict]:
    """Median per series and level; speedup is relative to one request."""
    rows = []
    for series, parallel in sorted({(b.series, b.parallel) for b in batches}):
        group = [b for b in batches if (b.series, b.parallel) == (series, parallel)]
        good = [b for b in group if all(r.ok for r in b.requests)]
        row: dict = {
            "series": series,
            "parallel": parallel,
            "runs": len(good),
            "failed": len(group) - len(good),
        }
        if good:
            totals = [sum(r.completion_tokens for r in b.requests) for b in good]
            row["wall_s"] = statistics.median(b.wall_s for b in good)
            row["tok_s"] = statistics.median(t / b.wall_s for t, b in zip(totals, good))
            row["out_tokens"] = statistics.median(totals)
            row["request_s"] = statistics.median(r.duration_s for b in good for r in b.requests)
            row["last_first_token_s"] = statistics.median(
                max(r.first_token_s or 0.0 for r in b.requests) for b in good
            )
        rows.append(row)
    base = {r["series"]: r for r in rows if r["parallel"] == 1 and "tok_s" in r}
    for row in rows:
        one = base.get(row["series"])
        if one is None or "tok_s" not in row:
            continue
        row["throughput_factor"] = row["tok_s"] / one["tok_s"]
        if row["series"] == "split":
            row["speedup"] = one["wall_s"] / row["wall_s"]
        else:  # compared with sending the same requests one after another
            row["speedup"] = row["parallel"] * one["wall_s"] / row["wall_s"]
    return rows


def format_table(rows: list[dict]) -> str:
    columns = (
        ("series", "Reihe", "{}"),
        ("parallel", "Parallel", "{}"),
        ("runs", "Laeufe", "{}"),
        ("failed", "Fehler", "{}"),
        ("wall_s", "Gesamt s", "{:.1f}"),
        ("request_s", "Je Aufruf s", "{:.1f}"),
        ("last_first_token_s", "Spaetester Start s", "{:.1f}"),
        ("out_tokens", "Ausgabe-Token", "{:.0f}"),
        ("tok_s", "Token/s", "{:.1f}"),
        ("throughput_factor", "Durchsatz x", "{:.2f}"),
        ("speedup", "Speedup", "{:.2f}"),
    )
    cells = [[title for _, title, _ in columns]]
    for row in rows:
        cells.append([fmt.format(row[key]) if key in row else "-" for key, _, fmt in columns])
    widths = [max(len(line[i]) for line in cells) for i in range(len(columns))]
    return "\n".join(
        "  ".join(value.rjust(width) for value, width in zip(line, widths)) for line in cells
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--levels", default="1,2,3,4", help="parallel requests, e.g. 1,2,3,4")
    parser.add_argument("--series", default="load,split")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--tokens", type=int, default=600, help="output tokens (split: in total)")
    parser.add_argument("--input-tokens", type=int, default=1800, help="approximate prompt size")
    parser.add_argument("--temperature", type=float, default=0.3)
    parser.add_argument("--reasoning-effort", help="e.g. none; not sent when omitted")
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument("--csv", default="llm_parallel_bench.csv", help="one line per request")
    args = parser.parse_args(argv)
    args.levels = [int(value) for value in args.levels.split(",")]
    args.series = [value.strip() for value in args.series.split(",")]
    if not set(args.series) <= {"load", "split"}:
        parser.error("--series: nur load und split")
    if min(args.levels) < 1 or args.repeat < 1:
        parser.error("--levels und --repeat muessen mindestens 1 sein")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    print(f"Modell {args.model} an {args.url}", flush=True)
    warmup = run_batch(args, "load", 1, 0).requests[0]  # loads the model
    if not warmup.ok:
        print(f"Aufwaermlauf gescheitert: {warmup.error}", file=sys.stderr)
        return 1

    batches: list[BatchResult] = []
    with open(args.csv, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, [f.name for f in fields(RequestResult)])
        writer.writeheader()
        # Levels alternate within each repeat, so drift hits all of them alike.
        for repeat in range(1, args.repeat + 1):
            for series in args.series:
                for parallel in args.levels:
                    batch = run_batch(args, series, parallel, repeat)
                    batches.append(batch)
                    writer.writerows(asdict(r) for r in batch.requests)
                    file.flush()
                    errors = [r.error for r in batch.requests if not r.ok]
                    print(
                        f"[{repeat}/{args.repeat}] {series} x{parallel}: {batch.wall_s:.1f} s"
                        + (f"  FEHLER: {errors[0]}" if errors else ""),
                        flush=True,
                    )

    print("\n" + format_table(summarize(batches)))
    print(f"\nEinzelwerte: {args.csv}")
    return 0 if all(r.ok for b in batches for r in b.requests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
