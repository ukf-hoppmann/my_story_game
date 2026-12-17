"""Summarize the LLM calls found in the structured application log.

Reads ``story-game.log`` (JSON lines, including its rotated ``.1``, ``.2``,
... files) and prints, per call type and model: number of calls, failures by
kind, mean/max duration and mean token counts. It only reads the sizes and
counters the backend logs (events ``llm.call`` and ``llm.response_invalid``);
no prompt or story text is ever in the log in the prod profile.

Usage, from the repository root::

    python -m tools.llm_log_report [Backend/logs/story-game.log]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_LOG = Path("Backend/logs/story-game.log")


@dataclass(slots=True)
class CallGroup:
    calls: int = 0
    failures: Counter[str] = field(default_factory=Counter)
    durations_ms: list[int] = field(default_factory=list)
    prompt_tokens: list[int] = field(default_factory=list)
    completion_tokens: list[int] = field(default_factory=list)
    reasoning_tokens: list[int] = field(default_factory=list)
    invalid_responses: int = 0


Report = dict[tuple[str, str], CallGroup]


def log_files(path: Path) -> list[Path]:
    """The log and its rotated files, oldest first."""

    rotated = []
    for candidate in path.parent.glob(path.name + ".*"):
        match = re.fullmatch(r"\.(\d+)", candidate.name[len(path.name) :])
        if match:
            rotated.append((int(match.group(1)), candidate))
    ordered = [file for _, file in sorted(rotated, reverse=True)]
    if path.exists():
        ordered.append(path)
    return ordered


def read_events(files: Iterable[Path]) -> Iterator[dict[str, object]]:
    for file in files:
        with file.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(entry, dict):
                    yield entry


def summarize(events: Iterable[dict[str, object]]) -> Report:
    report: Report = defaultdict(CallGroup)
    for event in events:
        name = event.get("event")
        if name not in {"llm.call", "llm.response_invalid"}:
            continue
        group = report[(str(event.get("call_type")), str(event.get("model")))]
        if name == "llm.response_invalid":
            group.invalid_responses += 1
            continue
        group.calls += 1
        if event.get("result") != "ok":
            group.failures[str(event.get("error_kind"))] += 1
        for key, values in (
            ("duration_ms", group.durations_ms),
            ("prompt_tokens", group.prompt_tokens),
            ("completion_tokens", group.completion_tokens),
            ("reasoning_tokens", group.reasoning_tokens),
        ):
            value = event.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                values.append(value)
    return dict(report)


def _mean(values: Sequence[int]) -> str:
    return f"{sum(values) / len(values):.0f}" if values else "-"


def format_report(report: Report) -> str:
    if not report:
        return "Keine LLM-Aufrufe im Log gefunden."
    lines: list[str] = []
    for (call_type, model), group in sorted(report.items()):
        failed = sum(group.failures.values())
        lines.append(f"{call_type} | {model}")
        lines.append(
            f"  Aufrufe: {group.calls}  Fehlschläge: {failed}"
            + (f" ({failed / group.calls:.0%})" if group.calls else "")
        )
        for kind, count in group.failures.most_common():
            lines.append(f"    {kind}: {count}")
        if group.invalid_responses:
            lines.append(f"  Ungültige Antworten (llm.response_invalid): {group.invalid_responses}")
        lines.append(
            f"  Dauer ms: Ø {_mean(group.durations_ms)}  max "
            f"{max(group.durations_ms) if group.durations_ms else '-'}"
        )
        lines.append(
            f"  Token Ø: Prompt {_mean(group.prompt_tokens)}  "
            f"Antwort {_mean(group.completion_tokens)}  "
            f"davon Reasoning {_mean(group.reasoning_tokens)}"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("log", nargs="?", type=Path, default=DEFAULT_LOG)
    arguments = parser.parse_args(argv)
    files = log_files(arguments.log)
    if not files:
        print(f"Keine Logdatei gefunden: {arguments.log}", file=sys.stderr)
        return 1
    print(format_report(summarize(read_events(files))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
