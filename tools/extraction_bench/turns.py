"""Gespeicherte Züge aus der Inhalts- und der Analysedatei laden.

Die Inhaltsdatei liefert Erzählung und Weltausschnitt als Text (Eintrag
``extract_story_turn_changes.request``), die Analysedatei die Basisrevision
(Feld ``base_revision`` derselben Logzeile, verbunden über die Inhalts-ID).
Ältere Züge ohne das Feld bekommen später eine geschätzte Revision.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

REQUEST_EVENT = "extract_story_turn_changes.request"


@dataclass(frozen=True, slots=True)
class StoredTurn:
    run_id: str
    input_id: str
    content_id: str
    timestamp: datetime
    narration: str
    logged_world: str
    base_revision: int | None
    """Aus der Analysedatei; ``None`` bei Zügen vor dieser Ergänzung."""


def log_files(path: Path) -> list[Path]:
    """Die Datei und ihre rotierten Dateien (``.1``, ``.2``, …), älteste zuerst."""

    rotated = []
    for candidate in path.parent.glob(path.name + ".*"):
        match = re.fullmatch(r"\.(\d+)", candidate.name[len(path.name) :])
        if match:
            rotated.append((int(match.group(1)), candidate))
    ordered = [file for _, file in sorted(rotated, reverse=True)]
    if path.exists():
        ordered.append(path)
    return ordered


def read_lines(files: Iterable[Path]) -> Iterator[dict[str, object]]:
    for file in files:
        with file.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(entry, dict):
                    yield entry


def _moment(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def base_revisions(analysis: Path) -> dict[str, int]:
    """Inhalts-ID → Basisrevision aus den Analysezeilen der Extraktions-Anfrage."""

    found: dict[str, int] = {}
    for entry in read_lines(log_files(analysis)):
        if entry.get("event") != REQUEST_EVENT:
            continue
        content, revision = entry.get("content"), entry.get("base_revision")
        if isinstance(content, str) and isinstance(revision, int) and not isinstance(revision, bool):
            found[content] = revision
    return found


def load_turns(content: Path, analysis: Path) -> list[StoredTurn]:
    """Alle gespeicherten Extraktions-Züge, älteste zuerst."""

    revisions = base_revisions(analysis)
    turns: list[StoredTurn] = []
    for entry in read_lines(log_files(content)):
        if entry.get("event") != REQUEST_EVENT:
            continue
        run_id, input_id = entry.get("run_id"), entry.get("input_id")
        content_id = entry.get("content_id")
        narration, world = entry.get("narration"), entry.get("world_state")
        moment = _moment(entry.get("timestamp"))
        if not (
            isinstance(run_id, str)
            and isinstance(input_id, str)
            and isinstance(content_id, str)
            and isinstance(narration, str)
            and isinstance(world, str)
            and moment is not None
        ):
            continue
        turns.append(
            StoredTurn(
                run_id, input_id, content_id, moment, narration, world,
                revisions.get(content_id),
            )
        )
    turns.sort(key=lambda turn: turn.timestamp)
    return turns


def select_turns(
    turns: list[StoredTurn],
    *,
    last: int | None = None,
    first: int | None = None,
    run_id: str | None = None,
    input_id: str | None = None,
    content_id: str | None = None,
) -> list[StoredTurn]:
    chosen = [
        turn
        for turn in turns
        if (run_id is None or turn.run_id.startswith(run_id))
        and (input_id is None or turn.input_id.startswith(input_id))
        and (content_id is None or turn.content_id.startswith(content_id))
    ]
    if first:
        return chosen[:first]
    return chosen[-last:] if last else chosen
