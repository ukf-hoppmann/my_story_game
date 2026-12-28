"""Vorschläge zweier Varianten zum Lesen nebeneinander (Markdown, enthält Spieltexte).

Der Report vergleicht keine Texte. Hier stehen je Zug und Wiederholung die
Erzählung und darunter die Vorschläge beider Varianten, je Bereich eine Tabelle.
Die erste Spalte zeigt den Unterschied: ``=`` gleich, ``≠`` beide, aber
verschieden, ``◀`` nur links, ``▶`` nur rechts. Grundlage sind die Antworten aus
``bench.content.jsonl``; Belege bleiben weg.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .bench import read_results
from .changes import AREAS
from .turns import read_lines

_TITLES = {
    "new_entities": "Neue Einträge",
    "entity_updates": "Geänderte Einträge",
    "added_links": "Neue Beziehungen",
    "removed_links": "Entfernte Beziehungen",
    "added_facts": "Neue Fakten",
    "removed_facts": "Entfernte Fakten",
    "deactivated_entities": "Verbrauchte Gegenstände",
    "scene": "Schauplatz",
}
_REFERENCES = ("handle", "source_ref", "target_ref", "subject_ref", "reference", "same_as")
_LINE = re.compile(r"^([elf]\d+) (.+)$")

Entry = tuple[str, str]
"""Schlüssel zum Zuordnen beider Seiten und der angezeigte Text."""


def names_of(world_state: str) -> dict[str, str]:
    """Handle → lesbare Bezeichnung aus den Zeilen des Weltausschnitts."""

    names: dict[str, str] = {}
    section = ""
    for line in world_state.splitlines():
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            continue
        match = _LINE.match(line)
        if match is None:
            continue
        handle, rest = match.groups()
        if handle.startswith("e"):
            rest = rest.partition(" | ")[0].partition(" — ")[0]
            if section == "register":
                rest = rest.partition(" ")[2]  # ohne die Art
            elif section == "entities":
                rest = rest.rpartition(" (")[0] or rest
            names.setdefault(handle, rest)
        else:
            names.setdefault(handle, rest)
    return names


def _text(value: Any) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{k}: {_text(v)}" for k, v in value.items() if v not in (None, "", [], {}))
    if isinstance(value, list):
        return "; ".join(_text(item) for item in value)
    return str(value)


def _entry(area: str, item: dict[str, Any], resolve: Callable[[str], str]) -> Entry:
    shown = {
        key: resolve(value) if key in _REFERENCES and isinstance(value, str) else value
        for key, value in item.items()
        if key not in ("evidence", "local_ref") and value not in (None, "", [], {})
    }
    if area == "new_entities":
        key = str(shown.get("label", "")).casefold()
    elif area == "added_links":
        key = "|".join(str(shown.get(k, "")) for k in ("source_ref", "kind", "target_ref"))
    elif area == "added_facts":
        key = str(shown.get("subject_ref", ""))
    elif area == "scene":
        key = str(shown.get("reference", ""))
    else:
        key = str(shown.get("handle", ""))
    return key, _text(shown)


def proposal_of(content: dict[str, Any]) -> tuple[dict[str, list[Entry]], int]:
    """Die Einträge je Bereich (Teilaufrufe zusammengeführt) und Zahl unlesbarer Antworten."""

    answers: list[dict[str, Any]] = []
    names: dict[str, str] = {}
    unreadable = 0
    for call in content.get("calls", []):
        for handle, name in names_of((call.get("prompt") or {}).get("world_state") or "").items():
            names.setdefault(handle, name)
        try:
            answer = json.loads(call.get("answer") or "")
        except ValueError:
            answer = None
        if isinstance(answer, dict):
            answers.append(answer)
        else:
            unreadable += 1
    new = {
        item["local_ref"]: str(item.get("label", item["local_ref"]))
        for answer in answers
        for item in answer.get("new_entities") or []
        if isinstance(item, dict) and isinstance(item.get("local_ref"), str)
    }

    def resolve(reference: str) -> str:
        if reference in new:
            return f"neu: {new[reference]}"
        if reference not in names:
            return reference
        return f"{reference} ({names[reference]})"

    found = {
        area: [
            _entry(area, item, resolve)
            for answer in answers
            for item in answer.get(area) or []
            if isinstance(item, dict)
        ]
        for area in AREAS
    }
    return found, unreadable


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _rows(left: list[Entry], right: list[Entry]) -> list[tuple[str, str, str]]:
    """Zuerst gleiche Texte paaren, dann gleiche Schlüssel, der Rest steht allein."""

    open_right = list(range(len(right)))
    partner: dict[int, int] = {}
    for same in (lambda a, b: a[1] == b[1], lambda a, b: a[0] == b[0]):
        for number, entry in enumerate(left):
            if number in partner:
                continue
            match = next((i for i in open_right if same(entry, right[i])), None)
            if match is not None:
                partner[number] = match
                open_right.remove(match)
    rows = []
    for number, (_, text) in enumerate(left):
        if number in partner:
            other = right[partner[number]][1]
            rows.append(("=" if other == text else "≠", text, other))
        else:
            rows.append(("◀", text, ""))
    rows += [("▶", "", right[i][1]) for i in open_right]
    return rows


def _status(variant: str, line: dict[str, Any] | None) -> str:
    if line is None:
        return f"{variant}: nicht gemessen"
    result = line.get("result") or {}
    if not result.get("valid"):
        return f"{variant}: fehlgeschlagen ({result.get('error')})"
    return f"{variant}: gültig"


def render_comparison(bench: Path, content: Path, variants: tuple[str, str]) -> str | None:
    """Markdown; ``None``, wenn es zu keiner der beiden Varianten Läufe gibt."""

    runs: dict[tuple[str, int, str], dict[str, dict[str, Any]]] = {}
    turns: dict[str, str] = {}
    for line in read_results(bench):
        if line.get("variant") not in variants:
            continue
        attempt = str(line.get("source_content_id"))
        turns.setdefault(attempt, f"{str(line.get('run_id'))[:8]}/{str(line.get('input_id'))[:8]}/{attempt[:8]}")
        setting = "".join(
            f", {name} {value}"
            for name, value in (
                ("Limit", line.get("limit_override")),
                ("denken", line.get("reasoning_override")),
            )
            if value is not None
        )
        key = (attempt, int(line.get("repeat") or 0), setting)
        runs.setdefault(key, {})[line["variant"]] = line
    if not runs:
        return None
    wanted = {line.get("bench_id") for found in runs.values() for line in found.values()}
    contents = {
        entry["bench_id"]: entry
        for entry in read_lines([content] if content.exists() else [])
        if entry.get("event") == "bench.content" and entry.get("bench_id") in wanted
    }
    left_id, right_id = variants
    out = [
        f"# Gegenüberstellung {left_id} und {right_id}",
        "",
        "Enthält Spieltexte; nur lokal verwenden. `=` gleich, `≠` verschieden, "
        f"`◀` nur {left_id}, `▶` nur {right_id}.",
    ]
    for attempt, label in turns.items():
        keys = sorted(key for key in runs if key[0] == attempt)
        narration = next(
            (
                text
                for key in keys
                for line in runs[key].values()
                for call in contents.get(line.get("bench_id"), {}).get("calls", [])
                if (text := (call.get("prompt") or {}).get("narration"))
            ),
            "(Erzählung nicht in der Inhaltsdatei)",
        )
        out += ["", f"## Zug {label}", "", f"Erzählung, {len(narration)} Zeichen:", ""]
        out += [f"> {part}" if part else ">" for part in narration.splitlines()]
        for key in keys:
            found = runs[key]
            out += ["", f"### Wiederholung {key[1]}{key[2]}", ""]
            out += [f"- {_status(variant, found.get(variant))}" for variant in variants]
            proposals: dict[str, dict[str, list[Entry]]] = {}
            for variant in variants:
                line = found.get(variant)
                if not line or not (line.get("result") or {}).get("valid"):
                    continue
                entry = contents.get(line.get("bench_id"))
                if entry is None:
                    out.append(f"- {variant}: Antwort fehlt in der Inhaltsdatei")
                    continue
                proposals[variant], unreadable = proposal_of(entry)
                if unreadable:
                    out.append(f"- {variant}: {unreadable} Antwort(en) nicht lesbar")
            if not proposals:
                continue
            nothing: dict[str, list[Entry]] = {area: [] for area in AREAS}
            sides = [proposals.get(variant, nothing) for variant in variants]
            if not any(sides[0][area] or sides[1][area] for area in AREAS):
                out += ["", "Keine Änderungen vorgeschlagen."]
            for area in AREAS:
                rows = _rows(sides[0][area], sides[1][area])
                if rows:
                    out += ["", f"**{_TITLES[area]}**", "", f"| | {left_id} | {right_id} |", "|---|---|---|"]
                    out += [f"| {mark} | {_cell(a)} | {_cell(b)} |" for mark, a, b in rows]
    return "\n".join(out) + "\n"
