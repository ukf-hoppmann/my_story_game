"""Report aus ``bench.jsonl``: je Variante und je Zug, als Text oder Markdown."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .bench import TWO_STEP_VARIANTS, read_results
from .changes import AREAS

Row = Sequence[str]


def _calls(line: dict[str, Any], key: str) -> int:
    return sum(call.get(key) or 0 for call in line.get("calls", []))


def thinking(line: dict[str, Any]) -> int:
    return _calls(line, "reasoning_tokens")


def _stats(values: list[float], digits: int = 0) -> str:
    if not values:
        return "–"
    mean = sum(values) / len(values)
    fmt = f"{{:.{digits}f}}"
    return f"{fmt.format(mean)} ({fmt.format(min(values))}–{fmt.format(max(values))})"


def _share(part: int, total: int) -> str:
    return "–" if total == 0 else f"{100 * part / total:.0f} %"


def variant_label(line: dict[str, Any]) -> str:
    limit = line.get("limit_override")
    reasoning = line.get("reasoning_override")
    return (
        f"{line['variant']}"
        + (f" @{limit}" if isinstance(limit, int) else "")
        + (f" denken={reasoning}" if isinstance(reasoning, str) else "")
    )


def _table(header: Row, rows: list[Row], fmt: str) -> list[str]:
    if fmt == "markdown":
        out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
        out += ["| " + " | ".join(row) + " |" for row in rows]
        return out
    widths = [max(len(str(item)) for item in column) for column in zip(header, *rows, strict=True)]
    out = ["  ".join(str(item).ljust(width) for item, width in zip(header, widths, strict=True)).rstrip()]
    out += [
        "  ".join(str(item).ljust(width) for item, width in zip(row, widths, strict=True)).rstrip()
        for row in rows
    ]
    return out


def _agreement(lines: list[dict[str, Any]], key: str) -> str:
    same = only_variant = only_reference = 0
    for line in lines:
        value = (line.get("agreement") or {}).get(key)
        if value:
            same += value["same"]
            only_variant += value["only_variant"]
            only_reference += value["only_reference"]
    total = same + only_variant + only_reference
    if total == 0:
        return "–"
    return f"{same} gleich / {only_variant} nur Variante / {only_reference} nur Referenz"


def _english(lines: list[dict[str, Any]]) -> str:
    """Englisch aussehende Texte; Zeilen ohne die Zählung (ältere) zählen nicht mit."""

    counts = [value for line in lines if (value := line["result"].get("language"))]
    if not counts:
        return "–"
    return f"{sum(c['english'] for c in counts)} von {sum(c['texts'] for c in counts)}"


def step_detail(group: list[dict[str, Any]]) -> list[str]:
    """Teilaufrufe (Mittel je Lauf) und Kennzahlen des ersten Schritts, falls die Variante mehrstufig ist."""

    steps: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for line in group:
        for call in line.get("calls", []):
            steps[call["step"]].append(call)
    out: list[str] = []
    if len(steps) > 1:
        for name, calls in steps.items():
            def mean(key: str) -> float:
                return sum(call.get(key) or 0 for call in calls) / len(calls)

            out.append(
                f"  Teilschritt {name} (Ø): Prompt {mean('prompt_tokens'):.0f}, "
                f"Antwort {mean('completion_tokens'):.0f}, Denken {mean('reasoning_tokens'):.0f} Token, "
                f"{mean('duration_s'):.1f} s ({len(calls)} Aufrufe)"
            )
        total = len(group)
        out.append(
            f"  Summe je Lauf (Ø): Denken {sum(thinking(line) for line in group) / total:.0f} Token, "
            f"{sum(line['duration_s'] for line in group) / total:.1f} s"
        )
    two = [line["two_step"] for line in group if line.get("two_step")]
    if two:
        def avg(key: str) -> float:
            return sum(item[key] for item in two) / len(two)

        out.append(
            f"  Schritt 1 (Ø): {avg('events'):.1f} Ereignisse ({avg('new_events'):.1f} neu), "
            f"{avg('handles'):.1f} Handles genannt, {avg('unknown_handles'):.1f} unbekannt, "
            f"Register {avg('register_entries'):.1f} Einträge"
        )
    return out


def by_variant(lines: list[dict[str, Any]], fmt: str) -> tuple[list[str], list[str]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for line in lines:
        groups[variant_label(line)].append(line)
    rows: list[Row] = []
    detail: list[str] = []
    for label in sorted(groups):
        group = groups[label]
        valid = [line for line in group if line["result"]["valid"]]
        areas = {
            area: [line["result"]["changes_by_area"][area] for line in valid] for area in AREAS
        }
        evidence_total = sum(line["result"]["evidence"]["with_evidence"] for line in valid)
        evidence_found = sum(line["result"]["evidence"]["found"] for line in valid)
        approved = [line for line in valid if line["result"]["approved"] is not None]
        rejections = Counter(
            line["result"]["rejection"] for line in approved if not line["result"]["approved"]
        )
        dropped_codes: Counter[str] = Counter()
        for line in approved:
            dropped_codes.update(line["result"].get("dropped_codes") or {})
        partial = sum(1 for line in approved if line["result"].get("dropped"))
        rows.append(
            (
                label,
                str(len(group)),
                _share(len(valid), len(group)),
                _stats([float(thinking(line)) for line in group]),
                _stats([line["duration_s"] for line in group]),
                _share(sum(1 for line in approved if line["result"]["approved"]), len(approved)),
                _share(evidence_found, evidence_total),
            )
        )
        per_area = ", ".join(
            f"{area} {sum(values) / len(values):.1f}" for area, values in areas.items() if values
        )
        excerpts = [line["excerpt"] for line in group if line.get("excerpt")]
        size = ""
        if excerpts:
            def mean(key: str) -> float:
                return sum(item.get(key, 0) for item in excerpts) / len(excerpts)

            size = (
                f"  Ausschnitt (Mittel): {mean('entities'):.1f} Entitäten voll, "
                f"{mean('name_list'):.1f} nur Namensliste, {mean('links'):.1f} Beziehungen, "
                f"{mean('facts'):.1f} Fakten; Namenstreffer {mean('name_hits'):.1f}"
            )
        detail += [
            f"{label}:",
            *([size] if size else []),
            f"  Änderungen je Bereich (Mittel): {per_area or '–'}",
            f"  Übereinstimmung mit V0:   {_agreement(group, 'with_v0')}",
            f"  Übereinstimmung mit Spiel: {_agreement(group, 'with_game')}",
            f"  Englische Texte: {_english(group)}",
            "  Ablehnungen: "
            + (", ".join(f"{code} ×{n}" for code, n in rejections.most_common()) or "keine"),
            f"  Teilweise freigegeben: {partial} von {len(approved)} Zügen; verworfene Einträge: "
            + (
                f"{sum(dropped_codes.values())} ("
                + ", ".join(f"{code} ×{n}" for code, n in dropped_codes.most_common())
                + ")"
                if dropped_codes
                else "keine"
            ),
        ]
        detail += step_detail(group)
        outside = [
            (line.get("agreement") or {}).get("reference_outside_excerpt") for line in group
        ]
        outside = [value for value in outside if value is not None]
        if label.split()[0] != "V0" and outside:
            detail.append(f"  Referenz-Änderungen außerhalb des Ausschnitts (Summe): {sum(outside)}")
    header = ("Variante", "Läufe", "Erfolg", "Denk-Token Ø (min–max)", "Dauer s Ø (min–max)", "angenommen", "Belege gefunden")
    return _table(header, rows, fmt), detail


def by_turn(lines: list[dict[str, Any]], fmt: str) -> list[str]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for line in lines:
        groups[(line["run_id"][:8], line["input_id"][:8], line["source_content_id"][:8])].append(line)
    rows: list[Row] = []
    for (run, input_id, attempt), group in sorted(groups.items(), key=lambda item: item[1][0]["timestamp"]):
        turn = group[0]["turn"]
        revision = f"{turn['base_revision']}" + ("*" if turn["base_revision_estimated"] else "")
        per_variant: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for line in group:
            per_variant[variant_label(line)].append(line)
        for label in sorted(per_variant):
            runs = per_variant[label]
            valid = [line for line in runs if line["result"]["valid"]]
            changes_total = [
                sum(line["result"]["changes_by_area"].values()) for line in valid
            ]
            ok = sum(1 for line in valid if line["result"]["approved"])
            rows.append(
                (
                    f"{run}/{input_id}/{attempt}", revision, str(turn["narration_chars"]), label,
                    f"{len(valid)}/{len(runs)}",
                    _stats([float(thinking(line)) for line in runs]),
                    _stats([line["duration_s"] for line in runs]),
                    _stats([float(value) for value in changes_total], 1),
                    f"{ok}/{len(valid)}",
                )
            )
    header = ("Zug (Lauf/Eingabe/Versuch)", "Rev.", "Zeichen", "Variante", "gültig", "Denk-Token", "Dauer s", "Änderungen", "angenommen")
    return _table(header, rows, fmt)


def _thinking_name(line: dict[str, Any]) -> str:
    reasoning = line.get("reasoning_override")
    if not isinstance(reasoning, str):
        return "an (Spiel)"
    if line["variant"] in TWO_STEP_VARIANTS and "/" not in reasoning:
        return f"{reasoning}/{reasoning}"
    return reasoning


def thinking_matrix(lines: list[dict[str, Any]], fmt: str) -> list[str]:
    """Je Variante und Denk-Einstellung: Kosten und Übereinstimmung mit V0 mit Denken."""

    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for line in lines:
        limit = line.get("limit_override")
        groups[(line["variant"], _thinking_name(line), "" if limit is None else str(limit))].append(line)
    rows: list[Row] = []
    for (variant, name, limit), group in sorted(groups.items()):
        valid = [line for line in group if line["result"]["valid"]]
        approved = [line for line in valid if line["result"]["approved"]]
        same = only_variant = only_v0 = 0
        compared = 0
        for line in valid:
            value = (line.get("agreement") or {}).get("with_v0")
            if value:
                compared += 1
                same += value["same"]
                only_variant += value["only_variant"]
                only_v0 += value["only_reference"]
        basis = variant == "V0" and name == "an (Spiel)"
        rows.append(
            (
                variant + (f" @{limit}" if limit else ""), name, str(len(group)),
                f"{len(valid)}/{len(group)}", f"{len(approved)}/{len(valid)}",
                _stats([line["duration_s"] for line in group]),
                _stats([float(thinking(line)) for line in group]),
                "Basis" if basis else ("–" if not compared else str(same)),
                "" if basis or not compared else str(only_variant),
                "" if basis or not compared else str(only_v0),
            )
        )
    header = (
        "Variante", "Denken (Ereignisse/Zuordnung)", "Läufe", "gültig", "angenommen",
        "Dauer s", "Denk-Token", "mit V0: gleich", "zu viel", "fehlt",
    )
    return _table(header, rows, fmt)


def render(bench_path: Path, fmt: str = "text") -> str:
    lines = list(read_results(bench_path))
    if not lines:
        return f"Keine Benchmarks in {bench_path}"
    table, detail = by_variant(lines, fmt)
    estimated = any(line["turn"]["base_revision_estimated"] for line in lines)
    mismatched = sum(1 for line in lines if not line["turn"]["world_matches_log"])
    out: list[str] = []
    h1, h2 = ("# Extraktions-Vergleich", "## ") if fmt == "markdown" else ("Extraktions-Vergleich", "")
    out += [h1, "", f"{len(lines)} Läufe aus {bench_path}", ""]
    out += [f"{h2}Je Variante", "", *table, "", *detail, ""]
    if any(isinstance(line.get("reasoning_override"), str) for line in lines):
        out += [
            f"{h2}Denk-Matrix", "",
            "Vergleich mit V0 bei Denken wie im Spiel (gleich / nur Variante = zu viel / nur V0 = fehlt), "
            "Summen über die verglichenen Läufe.", "",
            *thinking_matrix(lines, fmt), "",
        ]
    out += [f"{h2}Je Zug", "", *by_turn(lines, fmt), ""]
    if estimated:
        out.append("* Basisrevision geschätzt (Zug ohne `base_revision` im Log).")
    if mismatched:
        out.append(
            f"Hinweis: {mismatched} Läufe, deren nachgebauter Weltausschnitt vom Log abweicht "
            "(Revision womöglich falsch)."
        )
    return "\n".join(out).rstrip() + "\n"
